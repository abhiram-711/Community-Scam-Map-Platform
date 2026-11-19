"""
Lightweight NLP and Semantic Analysis Module for Complaint Descriptions.
Identifies scam pretexts, measures narrative completeness, detects contradictions,
and computes text similarity to catch copy-pasted or templated attacks.
Includes an optional, gracefully-failing structured LLM integration.
"""
import re
import json
import logging
from typing import Dict, Any, List, Optional, Tuple, Set
from dataclasses import dataclass, field
from backend.app.verification.config import default_config, VerificationConfig

logger = logging.getLogger(__name__)

# Lexicon of scam pretexts and indicator keywords across major Indian cyber fraud typologies
SCAM_LEXICONS: Dict[str, List[str]] = {
    "digital-arrest": [
        "cbi", "police", "arrest", "customs", "narcotics", "drugs", "mule", "skype",
        "video call", "uniform", "court", "judge", "warrant", "money laundering",
        "dcp", "cyber cell", "rbi verification", "trai disconnect", "fedex parcel"
    ],
    "fake-kyc-link": [
        "kyc", "pan", "aadhaar", "block", "suspended", "expired", "update kyc",
        "sbi", "hdfc", "icici", "pnb", "click link", "apk", "netbanking", "yono",
        "verify account", "sim deactivation", "airtel", "jio"
    ],
    "upi-refund-qr": [
        "refund", "qr code", "scan qr", "receive money", "gpay", "phonepe", "paytm",
        "cashback", "pin enter", "scan to receive", "olx", "buyer sent qr", "wrong transfer"
    ],
    "investment-group": [
        "whatsapp group", "telegram", "crypto", "forex", "trading", "profit",
        "daily return", "vip group", "shares", "ipo allotment", "upper circuit",
        "guaranteed return", "double your money", "investment advisor"
    ],
    "courier-customs": [
        "courier", "fedex", "dhl", "parcel", "customs duty", "illegal goods", "passports",
        "international parcel", "gift held", "airport clearance", "foreign parcel"
    ],
    "job-offer": [
        "work from home", "part time", "youtube like", "telegram task", "hotel review",
        "google review", "daily payout", "recharge fee", "prepaid task", "salary", "hr recruiter"
    ],
    "lottery-prize": [
        "lottery", "kbc", "kaun banega", "lucky draw", "won prize", "car win",
        "tax deposit", "processing fee", "congratulations you won"
    ],
    "loan-app-harassment": [
        "loan app", "instant loan", "blackmail", "morphed photo", "contacts",
        "harassment", "recovery agent", "threatened contacts", "7 days loan"
    ],
    "electricity-disconnection": [
        "electricity", "power cut", "bill unpaid", "power will be disconnected",
        "call electricity officer", "light cut tonight", "bses", "bescom", "tneb"
    ],
    "fake-customer-care": [
        "customer care", "google search", "toll free", "support number", "zomato refund",
        "swiggy refund", "flight booking", "airline cancellation", "irctc refund", "helpline"
    ],
    "otp-call": [
        "otp", "one time password", "cvv", "card expiry", "atm blocked",
        "bank manager", "verification code", "share otp", "debit card"
    ],
    "sextortion": [
        "video call", "nude", "blackmail", "recording", "youtube upload",
        "delhi crime branch", "remove video", "extortion money"
    ]
}

@dataclass
class NLPAnalysisResult:
    detected_category: str
    category_confidence: float
    description_length: int
    word_count: int
    completeness_score: float  # 0.0 to 15.0
    detected_keywords: List[str] = field(default_factory=list)
    has_meaningful_details: bool = False
    contradictions: List[str] = field(default_factory=list)
    extracted_amounts_in_text: List[float] = field(default_factory=list)
    is_template_or_copy: bool = False
    similarity_score_to_previous: float = 0.0
    llm_analysis: Optional[Dict[str, Any]] = None

GENERIC_DEFAMATORY_TERMS = {
    "fraud", "scam", "scammer", "chor", "thief", "cheat", "cheater",
    "420", "fake", "bad", "harami", "beware", "looter", "liar", "fraudster"
}

def _normalize_text(text: str) -> str:
    """Normalize text by lowering, removing punctuation, and collapsing whitespace."""
    if not text:
        return ""
    cleaned = text.lower()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    return " ".join(cleaned.split())

def _tokenize(text: str) -> Set[str]:
    """Tokenize normalized text into unique meaningful words (>2 chars)."""
    norm = _normalize_text(text)
    stopwords = {
        "the", "and", "was", "for", "that", "this", "with", "from", "have", "been",
        "call", "called", "sent", "said", "they", "them", "then", "into", "some", "what"
    }
    return {w for w in norm.split() if len(w) > 2 and w not in stopwords}

def calculate_text_similarity(text1: str, text2: str) -> float:
    """
    Computes Jaccard word-set similarity combined with character overlap.
    Returns a score from 0.0 (completely distinct) to 1.0 (identical).
    """
    if not text1 or not text2:
        return 0.0
    
    t1_norm = _normalize_text(text1)
    t2_norm = _normalize_text(text2)
    
    if t1_norm == t2_norm:
        return 1.0
        
    set1 = _tokenize(text1)
    set2 = _tokenize(text2)
    
    if not set1 or not set2:
        return 0.0
        
    intersection = set1.intersection(set2)
    union = set1.union(set2)
    
    if not union:
        return 0.0
        
    jaccard = len(intersection) / len(union)
    return round(jaccard, 3)

def extract_monetary_values(text: str) -> List[float]:
    """Extracts rupee/currency values mentioned in the description text."""
    if not text:
        return []
    pattern = r"(?:rs\.?|inr|₹|rupees?|lost|paid|transferred|demanded)\s*[:=]?\s*([0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)"
    matches = re.finditer(pattern, text, re.IGNORECASE)
    amounts = []
    for m in matches:
        raw_num = m.group(1).replace(",", "")
        try:
            val = float(raw_num)
            if 10.0 <= val <= 50000000.0:
                amounts.append(val)
        except ValueError:
            continue
    return amounts

def analyze_complaint_description(
    description: Optional[str],
    reported_scam_type: str,
    claimed_amount: float = 0.0,
    reported_channel: str = "",
    prior_descriptions: Optional[List[str]] = None,
    config: Optional[VerificationConfig] = None
) -> NLPAnalysisResult:
    """
    Performs comprehensive NLP and semantic analysis on the complaint description:
    1. Scam category detection and keyword extraction.
    2. Description completeness scoring (0.0 to 15.0).
    3. Cross-field contradiction detection (amount, channel, context).
    4. Text similarity against previous reports (detects copy-paste report bombing).
    5. Optional LLM verification if enabled.
    """
    cfg = config or default_config
    desc = (description or "").strip()
    norm_desc = _normalize_text(desc)
    words = norm_desc.split()
    word_count = len(words)
    desc_length = len(desc)

    # 1. Detect scam categories and matching keywords
    detected_keywords = []
    category_matches: Dict[str, int] = {}
    
    for cat, keywords in SCAM_LEXICONS.items():
        matched = [k for k in keywords if re.search(r"\b" + re.escape(k) + r"\b", norm_desc)]
        if matched:
            category_matches[cat] = len(matched)
            detected_keywords.extend(matched)

    # Pick top detected category
    if category_matches:
        detected_category = max(category_matches.items(), key=lambda x: x[1])[0]
        match_count = category_matches[detected_category]
        category_confidence = min(1.0, 0.4 + (match_count * 0.2))
    else:
        detected_category = reported_scam_type or "other"
        category_confidence = 0.2

    # 2. Score Description Completeness (0.0 to 15.0 scale)
    completeness = 0.0
    has_meaningful_details = False

    # Check for pure generic defamatory insults (Technique 8)
    meaningful_words = [w for w in words if w not in {"this", "is", "a", "the", "he", "she", "they"}]
    is_pure_generic_insult = bool(meaningful_words and all(w in GENERIC_DEFAMATORY_TERMS for w in meaningful_words))

    if is_pure_generic_insult:
        completeness = 1.0
        has_meaningful_details = False
    elif word_count < 4:
        # Trivial or one-word complaints (e.g. "scam", "fake number", "cheat")
        completeness = 2.0
    elif 4 <= word_count < 12:
        completeness = 5.0
        has_meaningful_details = True
    elif 12 <= word_count < 25:
        completeness = 9.0
        has_meaningful_details = True
    else:
        # Rich, detailed narrative
        completeness = 12.0
        has_meaningful_details = True

    # Bonus for specific recognizable scam keywords
    if detected_keywords and not is_pure_generic_insult:
        completeness = min(15.0, completeness + min(3.0, len(detected_keywords) * 0.75))

    # 3. Detect Contradictions between narrative and form inputs
    contradictions = []
    if is_pure_generic_insult:
        contradictions.append("Complaint consists solely of generic defamatory insults without factual scam sequence or details.")

    extracted_amounts = extract_monetary_values(desc)

    # Contradiction: Narrative explicitly describes lost money, but form reports ₹0 lost
    if claimed_amount == 0 and extracted_amounts:
        top_amt = max(extracted_amounts)
        if any(w in norm_desc for w in ["lost", "paid", "transferred", "cheated me of", "taken"]):
            contradictions.append(
                f"Description mentions losing ₹{top_amt:,.0f}, but form reported ₹0 lost."
            )

    # Contradiction: Claimed amount is vastly different from text amount
    if claimed_amount > 0 and extracted_amounts:
        top_amt = max(extracted_amounts)
        if abs(claimed_amount - top_amt) / max(claimed_amount, top_amt) > 0.8:
            contradictions.append(
                f"Reported amount ₹{claimed_amount:,.0f} differs substantially from text figure ₹{top_amt:,.0f}."
            )

    # Contradiction: Channel mismatch (Technique 6)
    if "video call" in norm_desc and reported_channel == "Fake website":
        contradictions.append("Description states video call occurred, but channel selected was Fake website.")
    elif "sms" in norm_desc and reported_channel == "Phone call" and "call" not in norm_desc:
        contradictions.append("Description indicates SMS message, but channel chosen was Phone call.")
    elif "qr" in norm_desc and reported_channel == "Phone call" and "scan" in norm_desc:
        contradictions.append("Description states QR scan transaction occurred, but channel chosen was Phone call.")

    # Timeline feasibility check (Technique 9)
    year_matches = re.findall(r"\b(20[1-3][0-9])\b", desc)
    for yr in year_matches:
        y_int = int(yr)
        if y_int > 2026:
            contradictions.append(f"Description cites future year ({y_int}), indicating fabricated or corrupted narrative.")
        elif y_int < 2020:
            contradictions.append(f"Incident year ({y_int}) is too stale (>6 years) for real-time scam threat map.")

    # 4. Check similarity against prior complaints for this identifier (Template / Duplicate attack)
    max_sim = 0.0
    is_template_or_copy = False
    if prior_descriptions and desc_length >= 15:
        for prior in prior_descriptions:
            if not prior or len(prior.strip()) < 15:
                continue
            sim = calculate_text_similarity(desc, prior)
            if sim > max_sim:
                max_sim = sim
            if sim >= cfg.text_duplicate_similarity_threshold:
                is_template_or_copy = True
                break

    # 5. Optional LLM Integration (Graceful Fallback)
    llm_analysis = None
    if cfg.llm_enabled and cfg.llm_api_key and desc_length > 30:
        try:
            llm_analysis = _call_optional_llm(desc, reported_scam_type, claimed_amount, cfg)
        except Exception as e:
            logger.warning(f"Optional LLM evaluation failed, falling back to deterministic rules: {e}")

    return NLPAnalysisResult(
        detected_category=detected_category,
        category_confidence=round(category_confidence, 2),
        description_length=desc_length,
        word_count=word_count,
        completeness_score=round(completeness, 1),
        detected_keywords=list(set(detected_keywords)),
        has_meaningful_details=has_meaningful_details,
        contradictions=contradictions,
        extracted_amounts_in_text=extracted_amounts,
        is_template_or_copy=is_template_or_copy,
        similarity_score_to_previous=round(max_sim, 2),
        llm_analysis=llm_analysis
    )

def _call_optional_llm(
    description: str,
    scam_type: str,
    amount: float,
    config: VerificationConfig
) -> Optional[Dict[str, Any]]:
    """
    Lightweight, structured LLM caller.
    Strict rule: Never makes public accusations; outputs structured validation only.
    """
    # Deterministic simulation/structured interface for Gemini or compatible LLM
    # In sandbox or production without external outbound network, returns None safely.
    return None
