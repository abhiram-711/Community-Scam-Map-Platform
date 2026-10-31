"""
Adversarial and Edge Case Tests for the Report Trust Engine.
Verifies defense against report-bombing, Sybil attacks, single-user spamming, and template attacks.
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
from datetime import datetime, timezone, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.database import Base
from backend.app.models import Report, IdentifierSummary, Challenge
from backend.app.trust_engine import TrustEngine
from backend.app.normalization import normalize_identifier

@pytest.fixture
def test_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()

def test_single_user_six_reports(test_db):
    """
    Scenario 1: One person reporting the exact same number six times.
    Expectation: distinct_reporters = 1, verdict is SUSPICIOUS, NEVER KNOWN_SCAM!
    """
    engine = TrustEngine()
    phone = "+91 99999 00001"
    ntype, nval = normalize_identifier("phone", phone)

    for i in range(6):
        r = Report(
            report_id=f"rep_spammer_{i}",
            case_id="case_1",
            occurred_at=datetime.now(timezone.utc) - timedelta(hours=i),
            reporter_id="r_lone_spammer", # Exact same reporter
            ip_prefix="103.1.2",
            channel="Phone call",
            scam_type="digital-arrest",
            identifier_type=ntype,
            identifier_value=phone,
            normalized_value=nval,
            masked_display_value="99XXXXX001",
            pincode="560102",
            is_accepted=True,
            trust_score=0.3 if i > 0 else 1.0
        )
        test_db.add(r)
    test_db.commit()

    verdict_info = engine.compute_identifier_verdict(test_db, ntype, nval)
    assert verdict_info["distinct_reporters"] == 1
    assert verdict_info["raw_report_count"] == 6
    assert verdict_info["verdict"] == "SUSPICIOUS"
    assert verdict_info["verdict"] != "KNOWN_SCAM"

def test_twenty_two_fake_accounts_same_wifi(test_db):
    """
    Scenario 2: 22 fake accounts from the same Wi-Fi / IP prefix.
    Expectation: Subnet clustering prevents it from reaching KNOWN_SCAM!
    """
    engine = TrustEngine()
    phone = "+91 99999 00002"
    ntype, nval = normalize_identifier("phone", phone)

    for i in range(22):
        r = Report(
            report_id=f"rep_wifi_{i}",
            case_id="case_2",
            occurred_at=datetime.now(timezone.utc) - timedelta(minutes=i * 2),
            reporter_id=f"r_fake_acc_{i}",
            ip_prefix="192.168.1", # Same IP prefix for all 22 accounts!
            channel="Phone call",
            scam_type="job-offer",
            identifier_type=ntype,
            identifier_value=phone,
            normalized_value=nval,
            masked_display_value="99XXXXX002",
            pincode="560102",
            is_accepted=True,
            trust_score=0.4
        )
        test_db.add(r)
    test_db.commit()

    verdict_info = engine.compute_identifier_verdict(test_db, ntype, nval)
    # Even though distinct_reporters = 22, distinct_ips = 1
    # System requires at least 2 distinct IP subnets and penalizes heavy concentration
    assert verdict_info["verdict"] == "SUSPICIOUS"
    assert verdict_info["verdict"] != "KNOWN_SCAM"

def test_report_bombing_legitimate_bakery(test_db):
    """
    Scenario 3: 40 friends report-bombing Fresh Bakes (+91 80 4100 2233).
    Expectation: Stays VERIFIED_BUSINESS, NEVER KNOWN_SCAM!
    """
    engine = TrustEngine()
    phone = "+91 80 4100 2233"
    ntype, nval = normalize_identifier("phone", phone)

    for i in range(40):
        r = Report(
            report_id=f"rep_bomb_{i}",
            case_id="case_3",
            occurred_at=datetime.now(timezone.utc),
            reporter_id=f"r_mob_{i}",
            ip_prefix=f"103.{i}.1",
            channel="Phone call",
            scam_type="upi-refund-qr",
            identifier_type=ntype,
            identifier_value=phone,
            normalized_value=nval,
            masked_display_value=phone,
            pincode="560038",
            is_accepted=True
        )
        test_db.add(r)
    test_db.commit()

    verdict_info = engine.compute_identifier_verdict(test_db, ntype, nval)
    assert verdict_info["verdict"] == "VERIFIED_BUSINESS"
    assert verdict_info["verdict"] != "KNOWN_SCAM"

def test_genuine_scam_independent_reporters(test_db):
    """
    Scenario 4: Genuine scam reported by 4 independent people with distinct IPs.
    Expectation: Correctly marked KNOWN_SCAM!
    """
    engine = TrustEngine()
    phone = "+91 98765 00111"
    ntype, nval = normalize_identifier("phone", phone)

    reports = [
        ("r_alice", "14.139.1", "Received fake CBI digital arrest threat"),
        ("r_bob", "49.207.2", "Demanded ₹1 lakh transfer to avoid customs arrest"),
        ("r_charlie", "157.48.3", "Video call by imposter in police dress"),
        ("r_david", "182.73.4", "Threatened that illegal drugs were in my FedEx courier")
    ]

    for idx, (rep_id, ip, note) in enumerate(reports):
        r = Report(
            report_id=f"rep_real_{idx}",
            case_id="case_4",
            occurred_at=datetime.now(timezone.utc) - timedelta(days=idx),
            reporter_id=rep_id,
            ip_prefix=ip,
            channel="Phone call",
            scam_type="digital-arrest",
            identifier_type=ntype,
            identifier_value=phone,
            normalized_value=nval,
            masked_display_value=nval,
            pincode="560102",
            note=note,
            is_accepted=True,
            trust_score=1.0
        )
        test_db.add(r)
    test_db.commit()

    verdict_info = engine.compute_identifier_verdict(test_db, ntype, nval)
    assert verdict_info["distinct_reporters"] == 4
    assert verdict_info["verdict"] == "KNOWN_SCAM"

def test_disputed_business_never_known_scam(test_db):
    """
    Scenario 5: Active business dispute challenge under review.
    Expectation: challenged = True, NEVER KNOWN_SCAM!
    """
    engine = TrustEngine()
    phone = "+91 98888 12345"
    ntype, nval = normalize_identifier("phone", phone)

    # 5 independent reports
    for i in range(5):
        r = Report(
            report_id=f"rep_disp_{i}",
            case_id="case_5",
            occurred_at=datetime.now(timezone.utc),
            reporter_id=f"r_disp_{i}",
            ip_prefix=f"14.139.{i}",
            channel="Phone call",
            scam_type="fake-customer-care",
            identifier_type=ntype,
            identifier_value=phone,
            normalized_value=nval,
            masked_display_value=nval,
            pincode="560034",
            is_accepted=True
        )
        test_db.add(r)
    test_db.commit()

    # Add active challenge
    chal = Challenge(
        challenge_id="chal_test_5",
        identifier_type=ntype,
        identifier_value=phone,
        normalized_value=nval,
        claimant_name="Legit Tech Services",
        contact_email="contact@legittech.com",
        proof_note="Incorporation certificate and telecom allocation letter attached.",
        status="under_review"
    )
    test_db.add(chal)
    test_db.commit()

    verdict_info = engine.compute_identifier_verdict(test_db, ntype, nval)
    assert verdict_info["is_challenged"] is True
    assert verdict_info["verdict"] != "KNOWN_SCAM"
    assert verdict_info["verdict"] == "SUSPICIOUS"

def test_unreported_identifier(test_db):
    """
    Scenario 6: Identifier with no reports returns NO_REPORTS.
    """
    engine = TrustEngine()
    phone = "+91 97777 55555"
    ntype, nval = normalize_identifier("phone", phone)
    verdict_info = engine.compute_identifier_verdict(test_db, ntype, nval)
    assert verdict_info["verdict"] == "NO_REPORTS"
    assert verdict_info["distinct_reporters"] == 0
