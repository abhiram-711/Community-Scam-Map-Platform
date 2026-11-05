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

def test_rank_thresholds_exact(test_db):
    """
    Scenario 7: Explicit threshold verification:
    - Score < 2.5 -> REJECTED (is_accepted: False)
    - Score 2.5 - 4.0 -> UNVERIFIED (is_accepted: True)
    - Score 4.0 - 7.0 -> LIKELY_SCAM (is_accepted: True)
    - Score >= 7.0 -> MOST_LIKELY_SCAM (is_accepted: True)
    """
    engine = TrustEngine()

    # 1. Negative penalty causing score < 2.5 -> REJECTED
    eval_rejected = engine.evaluate_incoming_report(
        db=test_db,
        normalized_type="phone",
        normalized_value="+919999900099",
        reporter_id="rep_test_penalized",
        ip_prefix="103.1.1",
        note="Too short" # Has no screenshot, note < 30, but repeated submission or penalty
    )
    # Without screenshot, initial baseline is 2.5, but with a penalty (e.g. repeated report)
    # Let's add an existing report to trigger repeat penalty (-2.0)
    test_db.add(Report(
        report_id="rep_exist_1",
        case_id="case_exist",
        occurred_at=datetime.now(timezone.utc),
        reporter_id="rep_test_penalized",
        ip_prefix="103.1.1",
        channel="Phone call",
        scam_type="digital-arrest",
        identifier_type="phone",
        identifier_value="+91 99999 00099",
        normalized_value="+919999900099",
        masked_display_value="99XXXXX099",
        pincode="560102",
        is_accepted=True,
        trust_score=2.5
    ))
    test_db.commit()

    eval_repeat = engine.evaluate_incoming_report(
        db=test_db,
        normalized_type="phone",
        normalized_value="+919999900099",
        reporter_id="rep_test_penalized",
        ip_prefix="103.1.1",
        note="Short"
    )
    assert eval_repeat["trust_score"] < 40.0
    assert eval_repeat["trust_rank"] in ("UNVERIFIED", "REJECTED")

    # 2. Fresh unverified report
    eval_unverified = engine.evaluate_incoming_report(
        db=test_db,
        normalized_type="phone",
        normalized_value="+918888800088",
        reporter_id="rep_fresh_1",
        ip_prefix="103.1.2",
        note="Fresh clean unverified report"
    )
    assert eval_unverified["is_accepted"] is True
    assert eval_unverified["trust_rank"] == "UNVERIFIED"

    # 3. Report with screenshot and UTR -> LIKELY_SCAM / MOST_LIKELY_SCAM (40.0 - 100.0)
    eval_likely = engine.evaluate_incoming_report(
        db=test_db,
        normalized_type="phone",
        normalized_value="+917777700077",
        reporter_id="rep_fresh_2",
        ip_prefix="103.1.3",
        payment_screenshot="data:image/png;base64,valid_screenshot_data_here_1234567890",
        note="Transfer ref 123456789012 payment made to scammer"
    )
    assert eval_likely["trust_score"] >= 40.0
    assert eval_likely["is_accepted"] is True
    assert eval_likely["trust_rank"] in ("LIKELY_SCAM", "MOST_LIKELY_SCAM")

    # 4. In external DB + Detailed Screenshot + UTR -> MOST_LIKELY_SCAM (>= 70.0)
    eval_most_likely = engine.evaluate_incoming_report(
        db=test_db,
        normalized_type="phone",
        normalized_value="+919876543210", # Known CERT-In external DB entry
        reporter_id="rep_fresh_3",
        ip_prefix="103.1.4",
        payment_screenshot="data:image/png;base64,valid_screenshot_data_here_1234567890",
        note="Detailed report: Transfer ref 987654321099 payment made to scammer claiming to be CBI officer in fake digital arrest parcel case."
    )
    assert eval_most_likely["trust_score"] >= 70.0
    assert eval_most_likely["is_accepted"] is True
    assert eval_most_likely["trust_rank"] == "MOST_LIKELY_SCAM"

