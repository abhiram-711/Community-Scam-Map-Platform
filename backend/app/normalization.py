"""
Identifier Normalization and Privacy Masking module.
Ensures identical entities are deduplicated correctly and privacy rules are strictly enforced.
"""
import re
from urllib.parse import urlparse
from typing import Optional, Tuple

class NormalizationError(ValueError):
    """Raised when an identifier is malformed or invalid."""
    pass

def normalize_phone(raw_value: str) -> str:
    """
    Normalizes Indian phone numbers, toll-free numbers, and national helplines:
    - 10-digit mobile (+91, 0, dashes, spaces) -> +91XXXXXXXXXX
    - STD landlines (+91 80 4100 2233) -> +918041002233
    - Toll-free (1800 XXXX, 1860 XXXX) -> digits only e.g. 18001600, 18604195555
    - Helplines (1930, 1909) -> digits only e.g. 1930, 1909
    Rejects junk like '12345' or invalid strings.
    """
    if not raw_value or not isinstance(raw_value, str):
        raise NormalizationError("Phone value cannot be empty")
    
    val = raw_value.strip()
    
    # Check for short helplines
    digits_only = re.sub(r"[^\d]", "", val)
    if digits_only in ("1930", "1909", "112", "100"):
        return digits_only
    
    # Toll-free numbers: 1800 or 1860 followed by digits (e.g. 1800 1600 = 8 digits, 1860 419 5555 = 10-11 digits)
    if digits_only.startswith("1800") or digits_only.startswith("1860"):
        if 8 <= len(digits_only) <= 11:
            return digits_only
        raise NormalizationError(f"Invalid toll-free number format: {val}")

    # Standard Indian mobile / landline with STD
    # Clean leading + or 0
    clean = re.sub(r"[\s\-\(\)]", "", val)
    
    # If starts with +91 or 91
    if clean.startswith("+91"):
        clean_num = clean[3:]
    elif clean.startswith("91") and len(clean) in (12, 13):
        clean_num = clean[2:]
    elif clean.startswith("0") and len(clean) in (11, 12):
        clean_num = clean[1:]
    else:
        clean_num = clean

    # Indian 10-digit mobile (starts with 6, 7, 8, 9)
    if len(clean_num) == 10 and clean_num[0] in "6789":
        return f"+91{clean_num}"
    
    # Indian landline with STD code (e.g., 8041002233 - 10 digits total)
    if len(clean_num) == 10 and clean_num.isdigit():
        return f"+91{clean_num}"
        
    # Landline with 11 digits (e.g. 080-XXXXXXXX)
    if len(clean_num) == 11 and clean_num.isdigit() and clean_num.startswith("0"):
        return f"+91{clean_num[1:]}"

    raise NormalizationError(f"Invalid phone number: {val}")


def normalize_upi(raw_value: str) -> str:
    """
    Normalizes UPI ID:
    - Lowercase
    - Remove spaces
    - Validate format: handle@provider
    Example: Ravi12@OKAXIS -> ravi12@okaxis
    """
    if not raw_value or not isinstance(raw_value, str):
        raise NormalizationError("UPI ID cannot be empty")
        
    clean = raw_value.strip().lower()
    clean = re.sub(r"\s+", "", clean)
    
    # Pattern: [a-zA-Z0-9.\-_]{2,}@[a-zA-Z0-9.\-_]{2,}
    upi_pattern = r"^[a-z0-9.\-_]{2,}@[a-z0-9.\-_]{2,}$"
    if not re.match(upi_pattern, clean):
        raise NormalizationError(f"Invalid UPI ID format: {raw_value}")
        
    return clean


def normalize_url(raw_value: str) -> str:
    """
    Normalizes URL:
    - https:// as canonical scheme
    - Remove www.
    - Remove query parameters (?...)
    - Remove fragment (#...)
    - Remove trailing slash
    - Lowercase hostname
    Example: http://www.sbi-kyc.in/pay?utm=sms -> https://sbi-kyc.in/pay
    """
    if not raw_value or not isinstance(raw_value, str):
        raise NormalizationError("URL cannot be empty")
        
    val = raw_value.strip()
    if not re.match(r"^https?://", val, re.IGNORECASE):
        # Prefix scheme for parsing if missing
        val = "https://" + val
        
    try:
        parsed = urlparse(val)
        port = parsed.port
    except ValueError as e:
        raise NormalizationError(f"Invalid URL: {raw_value}") from e

    hostname = (parsed.hostname or "").lower()
    if not hostname or "." not in hostname:
        raise NormalizationError(f"Invalid URL domain: {raw_value}")
        
    # Strip leading www.
    if hostname.startswith("www."):
        hostname = hostname[4:]
        
    # Validate hostname structure
    if len(hostname) < 4 or hostname.endswith("."):
        raise NormalizationError(f"Invalid URL hostname: {raw_value}")

    path = parsed.path
    if path.endswith("/") and len(path) > 1:
        path = path.rstrip("/")
    elif path == "/":
        path = ""
        
    port_part = f":{port}" if port and port not in (80, 443) else ""
    return f"https://{hostname}{port_part}{path}"


def normalize_sender_id(raw_value: str) -> str:
    """
    Normalizes SMS sender ID:
    - Extracts 6-character header without 2-letter prefix phone adds
    - Example: VM-HDFCBK, AD-HDFCBK, HDFCBK -> HDFCBK
    - Uppercase, alphanumeric, exactly 6 characters
    """
    if not raw_value or not isinstance(raw_value, str):
        raise NormalizationError("SMS sender ID cannot be empty")
        
    val = raw_value.strip().upper()
    # Check for prefix like 'VM-', 'AD-', 'DZ-', etc.
    if "-" in val:
        parts = val.split("-")
        code = parts[-1]
    else:
        # Or if 8 chars where first 2 are carrier prefix (e.g., ADHDFCBK)
        if len(val) == 8 and val[2:].isalnum():
            code = val[2:]
        else:
            code = val
            
    code = re.sub(r"[^A-Z0-9]", "", code)
    if len(code) != 6:
        raise NormalizationError(f"SMS sender ID must be a 6-character code, got: {val}")
        
    return code


def normalize_identifier(identifier_type: str, raw_value: str) -> Tuple[str, str]:
    """
    Dispatches to appropriate normalizer.
    Returns (normalized_type, normalized_value).
    """
    t = (identifier_type or "").strip().lower()
    if t in ("phone", "mobile", "tel"):
        return ("phone", normalize_phone(raw_value))
    elif t in ("upi", "vpa"):
        return ("upi", normalize_upi(raw_value))
    elif t in ("url", "link", "website"):
        return ("url", normalize_url(raw_value))
    elif t in ("sender_id", "sms_sender", "sender"):
        return ("sender_id", normalize_sender_id(raw_value))
    else:
        raise NormalizationError(f"Unsupported identifier type: {identifier_type}")


def mask_identifier(identifier_type: str, normalized_value: str, distinct_reporters: int) -> str:
    """
    Masks the identifier until at least 3 distinct people have reported it.
    - Phone: 98XXXXX210
    - UPI: r***@okaxis
    - URL: sbi***.in/...
    - Sender ID: HD****
    If distinct_reporters >= 3, returns the unmasked value.
    """
    if distinct_reporters >= 3:
        return normalized_value
        
    t = (identifier_type or "").strip().lower()
    
    if t == "phone":
        # Extract digits
        digits = re.sub(r"[^\d]", "", normalized_value)
        if len(digits) >= 10:
            last10 = digits[-10:]
            return f"{last10[:2]}XXXXX{last10[-3:]}"
        elif len(digits) > 4:
            return f"{digits[:2]}****{digits[-2:]}"
        else:
            return f"{digits[:1]}***"
            
    elif t == "upi":
        if "@" in normalized_value:
            handle, handle_domain = normalized_value.split("@", 1)
            prefix = handle[0] if handle else "u"
            return f"{prefix}***@{handle_domain}"
        return f"{normalized_value[:1]}***"
        
    elif t == "url":
        clean = normalized_value.replace("https://", "").replace("http://", "")
        parts = clean.split("/", 1)
        domain = parts[0]
        subparts = domain.split(".")
        if len(subparts) >= 2:
            main_part = subparts[0]
            masked_domain = f"{main_part[:3]}***.{'.'.join(subparts[1:])}"
        else:
            masked_domain = f"{domain[:3]}***"
        path_suffix = "/..." if len(parts) > 1 and parts[1] else ""
        return f"{masked_domain}{path_suffix}"
        
    elif t == "sender_id":
        if len(normalized_value) >= 2:
            return f"{normalized_value[:2]}****"
        return f"{normalized_value}****"
        
    return f"{normalized_value[:2]}****"
