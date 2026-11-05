"""
Verified entities, scam categories, and reporting channels from Appendix C.
Lookups on verified entities must return VERIFIED_BUSINESS, never a scam.
"""
from typing import Dict, Any, List

# Verified numbers, sender IDs, URLs, UPIs
# We map normalized values to their verified business information
VERIFIED_ENTITIES: List[Dict[str, str]] = [
    {"type": "phone", "value": "1930", "belongs_to": "National Cybercrime Helpline"},
    {"type": "phone", "value": "1909", "belongs_to": "TRAI Do Not Disturb"},
    {"type": "phone", "value": "18001600", "belongs_to": "HDFC Bank customer care"},
    {"type": "phone", "value": "18002600", "belongs_to": "HDFC Bank customer care"},
    {"type": "phone", "value": "18001080", "belongs_to": "ICICI Bank customer care"},
    {"type": "phone", "value": "18001234", "belongs_to": "State Bank of India customer care"},
    {"type": "phone", "value": "18002100", "belongs_to": "State Bank of India customer care"},
    {"type": "phone", "value": "18604195555", "belongs_to": "Axis Bank customer care"},
    {"type": "phone", "value": "18602662666", "belongs_to": "Kotak Mahindra Bank customer care"},
    {"type": "sender_id", "value": "HDFCBK", "belongs_to": "HDFC Bank SMS sender"},
    {"type": "sender_id", "value": "ICICIB", "belongs_to": "ICICI Bank SMS sender"},
    {"type": "sender_id", "value": "SBIINB", "belongs_to": "State Bank of India SMS sender"},
    {"type": "sender_id", "value": "AXISBK", "belongs_to": "Axis Bank SMS sender"},
    {"type": "sender_id", "value": "KOTAKB", "belongs_to": "Kotak Mahindra Bank SMS sender"},
    {"type": "url", "value": "https://cybercrime.gov.in", "belongs_to": "National Cyber Crime Reporting Portal"},
    {"type": "url", "value": "https://sancharsaathi.gov.in", "belongs_to": "Sanchar Saathi"},
    {"type": "phone", "value": "+918041002233", "belongs_to": "Fresh Bakes, Indiranagar (made up)"},
    {"type": "phone", "value": "+918025530190", "belongs_to": "Koramangala Pharmacy (made up)"},
    {"type": "upi", "value": "freshbakes@okaxis", "belongs_to": "Fresh Bakes, Indiranagar (made up)"},
]

KNOWN_SCAM_TYPES: Dict[str, str] = {
    "digital-arrest": "Digital arrest video call: fake police say you are under arrest",
    "fake-kyc-link": "Fake KYC update link that copies a bank's page",
    "upi-refund-qr": "UPI refund QR scam: 'scan to receive' actually sends money",
    "investment-group": "WhatsApp investment group with fake profits",
    "courier-customs": "Parcel held at customs, 'pay a fine'",
    "job-offer": "Work-from-home task job that asks for deposits",
    "lottery-prize": "Lottery or prize win that needs a fee",
    "loan-app-harassment": "Instant loan app that threatens your contacts",
    "electricity-disconnection": "'Power cut tonight' SMS",
    "fake-customer-care": "Fake customer care number from a search result",
    "otp-call": "OTP or card verification call",
    "sextortion": "Video call extortion",
}

REPORT_CHANNELS = [
    "Phone call",
    "SMS or WhatsApp",
    "QR code",
    "Fake website",
    "UPI request",
    "Something else"
]

# Known national cybercrime intelligence database / advisories
EXTERNAL_SCAM_DATABASE: Dict[str, str] = {
    "+919876543210": "Digital arrest mule syndicate (CERT-In / I4C Alert)",
    "+919123456780": "Part-time task deposit mule ring",
    "fastloan@paytm": "Predatory instant loan extortion VPA",
    "https://sbi-kyc.in": "Malicious phishing clone (TRAI Takedown List)"
}
