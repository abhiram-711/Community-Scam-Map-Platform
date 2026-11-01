"""
OCR Service using Native Windows Media OCR.
Performs text extraction, phone number discovery, UPI UTR detection, and amount parsing from images.
Zero external cloud dependencies, offline, deterministic and secure.
"""
import os
import re
import json
import base64
import subprocess
from typing import Dict, Any, List, Optional, Tuple

WORKER_SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), "ocr_worker.ps1"))

def run_native_ocr(image_input: str) -> Dict[str, Any]:
    """
    Executes Windows Native OCR on the provided image (file path or base64 string).
    Returns dictionary with success flag, extracted text, and individual text lines.
    """
    if not image_input or len(image_input.strip()) < 20:
        return {"success": False, "error": "Empty or invalid image data", "text": "", "lines": []}

    try:
        # Check if input is an existing file path
        if os.path.isfile(image_input):
            proc = subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", WORKER_SCRIPT, "-ImagePath", image_input],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=10
            )
        else:
            # Pass base64 data via stdin
            b64_data = image_input.strip()
            proc = subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", WORKER_SCRIPT, "-FromStdin"],
                input=b64_data,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=10
            )

        if proc.returncode == 0 and proc.stdout.strip():
            # Parse output json
            output_lines = [line.strip() for line in proc.stdout.strip().splitlines() if line.strip().startswith("{")]
            if output_lines:
                data = json.loads(output_lines[-1])
                return {
                    "success": data.get("success", False),
                    "text": data.get("text", ""),
                    "lines": data.get("lines", []),
                    "error": data.get("error")
                }
    except Exception as e:
        return {"success": False, "error": str(e), "text": "", "lines": []}

    return {"success": False, "error": "OCR execution produced no valid output", "text": "", "lines": []}


def extract_phone_numbers(text: str) -> List[str]:
    """
    Extracts 10-digit Indian phone numbers and emergency helplines from OCR text.
    Returns normalized 10-digit strings (e.g. '9876543210').
    """
    if not text:
        return []

    candidates = []

    # Helplines
    for h in ["1930", "1909", "112", "100"]:
        if re.search(r"\b" + h + r"\b", text):
            candidates.append(h)

    # Patterns like +91 98765 43210, 098765-43210, +91-9876543210, 9876543210
    pattern = r"(?:(?:\+?91|0)?[-\s]?)?([6-9]\d{4}[-\s]?\d{5})\b"
    for m in re.finditer(pattern, text):
        clean = re.sub(r"\D", "", m.group(1))
        if len(clean) == 10 and clean[0] in "6789":
            candidates.append(clean)

    # Standalone 10 digit matches starting with 6-9
    for m in re.finditer(r"\b([6-9]\d{9})\b", text):
        candidates.append(m.group(1))

    # Deduplicate while preserving order
    seen = set()
    result = []
    for c in candidates:
        if c not in seen:
            seen.add(c)
            result.append(c)
    return result


def extract_sms_sender_ids(text: str) -> List[str]:
    """
    Extracts 6-letter SMS sender codes (e.g. 'HDFCBK', 'SBIINB', 'AXISBK', 'VM-HDFCBK' -> 'HDFCBK').
    """
    if not text:
        return []

    matches = re.findall(r"\b(?:[A-Za-z]{2}-)?([A-Za-z]{6})\b", text)
    seen = set()
    result = []
    for m in matches:
        upper = m.upper()
        if upper not in seen:
            seen.add(upper)
            result.append(upper)
    return result


def extract_amounts(text: str) -> List[float]:
    """
    Extracts monetary transaction amounts from payment receipts.
    Handles ₹, Rs, INR, comma separators, and decimals.
    """
    if not text:
        return []

    amounts = []

    # Priority 1: Amounts preceded by currency symbols or payment keywords
    curr_patterns = [
        r"(?:₹|Rs\.?|INR)[\s:]*([0-9]{1,3}(?:,[0-9]{2,3})+(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)",
        r"(?:Paid|Debited|Amount|Amt|Total|Sent|Transfer(?:red)?)[:\s=]*₹?[\s:]*([0-9]{1,3}(?:,[0-9]{2,3})+(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)",
    ]

    for pat in curr_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            raw = m.group(1).replace(",", "")
            try:
                val = float(raw)
                if 1.0 <= val <= 5000000.0:  # Sensible range for UPI/retail transfers
                    amounts.append(val)
            except ValueError:
                pass

    # Priority 2: Standalone currency with 2 decimals (e.g., 2500.00, 150.00)
    decimal_matches = re.finditer(r"\b([0-9]{1,6}\.[0-9]{2})\b", text)
    for m in decimal_matches:
        try:
            val = float(m.group(1))
            if 1.0 <= val <= 5000000.0:
                amounts.append(val)
        except ValueError:
            pass

    # Deduplicate while preserving order
    seen = set()
    result = []
    for a in amounts:
        rounded = round(a, 2)
        if rounded not in seen:
            seen.add(rounded)
            result.append(rounded)
    return result


def extract_utrs(text: str) -> List[str]:
    """
    Extracts 12-digit UPI Transaction Reference (UTR) numbers.
    """
    if not text:
        return []

    utrs = []

    # Explicit UTR / Ref ID patterns
    explicit = re.finditer(r"(?:UTR|UPI\s*Ref(?:\s*No|\s*ID)?|Ref(?:\s*No|\s*ID)?|Txn\s*ID|Transaction\s*ID|RRN)[_:\s=]*([0-9]{12})\b", text, re.IGNORECASE)
    for m in explicit:
        utrs.append(m.group(1))

    # General 12-digit number pattern
    general = re.finditer(r"\b([0-9]{12})\b", text)
    for m in general:
        utrs.append(m.group(1))

    # Deduplicate while preserving order
    seen = set()
    result = []
    for u in utrs:
        if u not in seen:
            seen.add(u)
            result.append(u)
    return result


def analyze_image_evidence(image_data: str) -> Dict[str, Any]:
    """
    Full OCR pipeline for uploaded screenshot evidence.
    Returns extracted text, detected phones, sender codes, amounts, and UTRs.
    """
    ocr_res = run_native_ocr(image_data)
    text = ocr_res.get("text", "")
    lines = ocr_res.get("lines", [])

    phones = extract_phone_numbers(text)
    senders = extract_sms_sender_ids(text)
    amounts = extract_amounts(text)
    utrs = extract_utrs(text)

    return {
        "success": ocr_res.get("success", False),
        "ocr_text": text,
        "lines": lines,
        "phones": phones,
        "sender_ids": senders,
        "amounts": amounts,
        "utrs": utrs,
        "error": ocr_res.get("error")
    }
