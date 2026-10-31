"""
Cryptographic License Verification System using PyNaCl (Ed25519).
Protects against tampering, expiration, and server clock rollback.
"""
import json
import base64
import os
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Tuple
import nacl.signing
import nacl.encoding
import nacl.exceptions
from dateutil import parser as date_parser

# Built-in public key for default license authority
# Matches DEV_SIGNING_SEED_HEX (112233...):
DEFAULT_VERIFY_KEY_HEX = "efa857aff6c8039909d8427a66dec4f12d0271d89576fc71585815e4c2c79845"

class LicenseManager:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(LicenseManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, public_key_hex: Optional[str] = None, license_file_path: Optional[str] = None):
        if getattr(self, "_initialized", False):
            return
            
        self.public_key_hex = public_key_hex or os.getenv("LICENSE_PUBLIC_KEY_HEX", DEFAULT_VERIFY_KEY_HEX)
        self.license_file_path = license_file_path or os.getenv("LICENSE_FILE_PATH", "backend/data/license.json")
        self.verify_key = nacl.signing.VerifyKey(self.public_key_hex, encoder=nacl.encoding.HexEncoder)
        
        # State tracking
        self.current_license: Optional[Dict[str, Any]] = None
        self.last_observed_timestamp: Optional[datetime] = None
        self.clock_rollback_detected: bool = False
        
        # Load license from disk if exists, otherwise generate default active license
        self._load_or_create_default()
        self._initialized = True

    def _canonical_payload(self, licensee: str, expires_at: str) -> bytes:
        """Deterministically format message for signing/verification."""
        data = {"expires_at": expires_at, "licensee": licensee}
        return json.dumps(data, sort_keys=True, separators=(',', ':')).encode('utf-8')

    def verify_license_signature(self, licensee: str, expires_at: str, signature_str: str) -> bool:
        """Verify the Ed25519 signature against licensee and expires_at."""
        try:
            # Decode signature (supports hex or base64)
            try:
                sig_bytes = bytes.fromhex(signature_str)
            except ValueError:
                sig_bytes = base64.b64decode(signature_str)
                
            payload = self._canonical_payload(licensee, expires_at)
            self.verify_key.verify(payload, sig_bytes)
            return True
        except (nacl.exceptions.BadSignatureError, Exception):
            return False

    def validate_license_dict(self, license_data: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validate license structure, signature, expiration, and monotonic clock.
        Returns (is_valid, reason).
        """
        if not isinstance(license_data, dict):
            return False, "License must be a JSON object"
            
        licensee = license_data.get("licensee")
        expires_at_str = license_data.get("expires_at")
        signature = license_data.get("signature")
        
        if not licensee or not expires_at_str or not signature:
            return False, "Missing required fields: licensee, expires_at, signature"
            
        # 1. Verify cryptographic signature
        if not self.verify_license_signature(licensee, expires_at_str, signature):
            return False, "Invalid cryptographic signature"
            
        # 2. Parse expiration date
        try:
            expires_at = date_parser.isoparse(expires_at_str)
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
        except Exception as e:
            return False, f"Invalid date format in expires_at: {e}"
            
        # 3. Monotonic clock check
        now = datetime.now(timezone.utc)
        if self.last_observed_timestamp and now < (self.last_observed_timestamp):
            # Allow minor jitter of up to 5 seconds
            delta = (self.last_observed_timestamp - now).total_seconds()
            if delta > 5:
                self.clock_rollback_detected = True
                return False, "Server clock manipulation detected (clock went backwards)"
                
        self.last_observed_timestamp = now

        # 4. Expiration check
        if now >= expires_at:
            return False, f"LICENSE_EXPIRED at {expires_at_str}"
            
        return True, "OK"

    def is_active(self) -> Tuple[bool, str]:
        """Check if current active license is valid and not expired."""
        if not self.current_license:
            return False, "No license installed"
        return self.validate_license_dict(self.current_license)

    def load_license(self, license_data: Dict[str, Any]) -> Tuple[bool, str]:
        """Install or update a license dynamically without server restart."""
        is_valid, reason = self.validate_license_dict(license_data)

        # Expired licenses with a valid signature are retained so status can
        # report their expiry, but malformed or otherwise invalid uploads must
        # not replace a currently working license.
        if not is_valid and not reason.startswith("LICENSE_EXPIRED at "):
            return False, reason
        
        self.current_license = license_data
        
        # Persist to file if possible
        try:
            os.makedirs(os.path.dirname(self.license_file_path), exist_ok=True)
            with open(self.license_file_path, "w", encoding="utf-8") as f:
                json.dump(license_data, f, indent=2)
        except Exception:
            pass
            
        return is_valid, reason

    def get_status(self) -> Dict[str, Any]:
        """Return public license info."""
        if not self.current_license:
            return {"active": False, "licensee": None, "expires_at": None, "status": "NO_LICENSE"}
            
        is_valid, reason = self.validate_license_dict(self.current_license)
        return {
            "licensee": self.current_license.get("licensee"),
            "expires_at": self.current_license.get("expires_at"),
            "valid": is_valid,
            "status": "VALID" if is_valid else ("LICENSE_EXPIRED" if "LICENSE_EXPIRED" in reason else "INVALID"),
            "reason": reason
        }

    def _load_or_create_default(self):
        """Loads existing license file or generates an initial valid license."""
        if os.path.exists(self.license_file_path):
            try:
                with open(self.license_file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.current_license = data
                    return
            except Exception:
                pass
                
        # Generate default built-in active license for Hackathon / Evaluation
        # Valid until Nov 2027
        from nacl.signing import SigningKey
        # Default dev signing key (corresponds to DEFAULT_VERIFY_KEY_HEX)
        dev_seed = bytes.fromhex("1122334455667788990011223344556677889900112233445566778899001122")
        signing_key = SigningKey(dev_seed)
        
        licensee = "Community Scam Map Demo"
        expires_at = "2027-12-31T23:59:59+05:30"
        payload = self._canonical_payload(licensee, expires_at)
        signed = signing_key.sign(payload)
        sig_hex = signed.signature.hex()
        
        default_lic = {
            "licensee": licensee,
            "expires_at": expires_at,
            "signature": sig_hex
        }
        self.load_license(default_lic)

license_manager = LicenseManager()
