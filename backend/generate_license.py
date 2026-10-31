"""
Utility script to generate signed licenses for Community Scam Map.
Demonstrates Ed25519 cryptographic signing, license creation, expiry simulation, and verification.
"""
import sys
import os
import json
from datetime import datetime, timedelta, timezone
import nacl.signing
import nacl.encoding

# Development Ed25519 private seed (32 bytes)
DEV_SIGNING_SEED_HEX = "1122334455667788990011223344556677889900112233445566778899001122"

def canonical_payload(licensee: str, expires_at: str) -> bytes:
    data = {"expires_at": expires_at, "licensee": licensee}
    return json.dumps(data, sort_keys=True, separators=(',', ':')).encode('utf-8')

def create_license(licensee: str, expires_at: str, seed_hex: str = DEV_SIGNING_SEED_HEX) -> dict:
    signing_key = nacl.signing.SigningKey(bytes.fromhex(seed_hex))
    payload = canonical_payload(licensee, expires_at)
    signed = signing_key.sign(payload)
    signature_hex = signed.signature.hex()
    
    return {
        "licensee": licensee,
        "expires_at": expires_at,
        "signature": signature_hex
    }

def print_key_info():
    signing_key = nacl.signing.SigningKey(bytes.fromhex(DEV_SIGNING_SEED_HEX))
    verify_key = signing_key.verify_key
    print(f"Public Key (Hex): {verify_key.encode(encoder=nacl.encoding.HexEncoder).decode('utf-8')}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python generate_license.py keys")
        print("  python generate_license.py generate <licensee> <minutes_from_now>")
        print("  python generate_license.py demo_bundle")
        sys.exit(0)

    cmd = sys.argv[1]
    if cmd == "keys":
        print_key_info()
    elif cmd == "generate":
        licensee = sys.argv[2] if len(sys.argv) > 2 else "Demo Bank"
        minutes = int(sys.argv[3]) if len(sys.argv) > 3 else 60
        exp_time = datetime.now(timezone.utc) + timedelta(minutes=minutes)
        exp_str = exp_time.isoformat()
        lic = create_license(licensee, exp_str)
        print(json.dumps(lic, indent=2))
    elif cmd == "demo_bundle":
        os.makedirs("data", exist_ok=True)
        # 1. Active long-term license
        now = datetime.now(timezone.utc)
        long_lic = create_license("Demo Bank (1 Year)", (now + timedelta(days=365)).isoformat())
        with open("data/license_valid_1year.json", "w") as f:
            json.dump(long_lic, f, indent=2)

        # 2. 5-minute license (for demo step 2)
        five_min_lic = create_license("Demo Bank (5 Min Demo)", (now + timedelta(minutes=5)).isoformat())
        with open("data/license_expires_5min.json", "w") as f:
            json.dump(five_min_lic, f, indent=2)

        # 3. Already expired license (for immediate testing)
        expired_lic = create_license("Demo Bank (Expired)", (now - timedelta(minutes=10)).isoformat())
        with open("data/license_expired.json", "w") as f:
            json.dump(expired_lic, f, indent=2)

        print("Generated demo bundle in backend/data/:")
        print(" - license_valid_1year.json")
        print(" - license_expires_5min.json")
        print(" - license_expired.json")
