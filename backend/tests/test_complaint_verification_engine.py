"""
Comprehensive Automated Test Suite for Fake vs. Genuine Complaint Detection Engine.
Validates the 10 Required Scenarios from PRD Section 12:
- TEST 1: One user submits same complaint six times -> 1 distinct reporter.
- TEST 2: Forty coordinated fake complaints target a legitimate bakery -> Not KNOWN_SCAM.
- TEST 3: Twenty-two suspicious accounts report from one IP prefix -> detects suspicious independence.
- TEST 4: Five independent users submit meaningful complaints -> credibility & corroboration increase.
- TEST 5: Genuine scam receives reporting spike -> spike does NOT cause rejection.
- TEST 6: User submits junk identifier (12345) -> rejected with HTTP 400.
- TEST 7: Complaint with no screenshot/evidence -> low confidence, but NOT fake.
- TEST 8: Verified business receives reports -> VERIFIED_BUSINESS takes precedence.
- TEST 9: Business submits dispute -> identifier placed under review.
- TEST 10: Same phone number in multiple formats -> all resolve to same normalized identifier.
Plus unit tests for calculate_trust_score, evidence analysis, and NLP scam detection.
"""
import pytest
from datetime import datetime, timezone, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.database import Base
from backend.app.models import Report, IdentifierSummary, Challenge
from backend.app.normalization import normalize_identifier, NormalizationError
from backend.app.trust_engine import TrustEngine
from backend.app.verification.config import VerificationConfig
from backend.app.verification.scoring_engine import calculate_trust_score
from backend.app.verification.corroboration import calculate_independent_corroboration
from backend.app.verification.evidence_analyzer import analyze_evidence
from backend.app.verification.nlp_analyzer import analyze_complaint_description
from backend.app.verification.abuse_detector import detect_abuse_patterns
from backend.app.verification.service import complaint_verification_service

@pytest.fixture
def db():
    """Isolated in-memory SQLite database for clean test execution."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()

def test_scenario_1_single_user_six_reports(db):
    """
    TEST 1: One user submits the same complaint six times.
    Expected: Exactly one distinct reporter; never becomes KNOWN_SCAM.
    """
    engine = TrustEngine()
    phone = "+91 98765 00001"
    ntype, nval = normalize_identifier("phone", phone)

    for i in range(6):
        eval_res = engine.evaluate_incoming_report(
            db=db,
            normalized_type=ntype,
            normalized_value=nval,
            reporter_id="r_same_spammer",
            ip_prefix="103.21.58",
            amount_lost_inr=0.0,
            note=f"Call from scammer iteration {i}"
        )
        rep = Report(
            report_id=f"rep_spammer_{i}",
            case_id="case_s1",
            occurred_at=datetime.now(timezone.utc) - timedelta(minutes=i * 5),
            reporter_id="r_same_spammer",
            ip_prefix="103.21.58",
            channel="Phone call",
            scam_type="digital-arrest",
            identifier_type=ntype,
            identifier_value=phone,
            normalized_value=nval,
            masked_display_value="98XXXXX001",
            pincode="560102",
            is_accepted=eval_res["is_accepted"],
            trust_score=eval_res["trust_score"],
            trust_rank=eval_res["trust_rank"]
        )
        db.add(rep)
        db.commit()

    verdict_info = engine.compute_identifier_verdict(db, ntype, nval)
    assert verdict_info["distinct_reporters"] == 1
    assert verdict_info["raw_report_count"] == 6
    assert verdict_info["verdict"] != "KNOWN_SCAM"
    assert verdict_info["verdict"] in ("SUSPICIOUS", "NO_REPORTS")

def test_scenario_2_forty_coordinated_complaints_bakery(db):
    """
    TEST 2: Forty coordinated fake complaints target a legitimate bakery (+91 80 4100 2233).
    Expected: The identifier must NOT become KNOWN_SCAM (stays VERIFIED_BUSINESS).
    """
    engine = TrustEngine()
    bakery_phone = "+91 80 4100 2233"
    ntype, nval = normalize_identifier("phone", bakery_phone)

    for i in range(40):
        rep = Report(
            report_id=f"rep_mob_{i}",
            case_id="case_bakery",
            occurred_at=datetime.now(timezone.utc) - timedelta(minutes=i),
            reporter_id=f"r_friend_{i}",
            ip_prefix=f"103.{i % 5}.1",
            channel="Phone call",
            scam_type="upi-refund-qr",
            identifier_type=ntype,
            identifier_value=bakery_phone,
            normalized_value=nval,
            masked_display_value=bakery_phone,
            pincode="560038",
            is_accepted=True,
            trust_score=2.5,
            note="This bakery took my money and didn't refund"
        )
        db.add(rep)
    db.commit()

    verdict_info = engine.compute_identifier_verdict(db, ntype, nval)
    assert verdict_info["verdict"] == "VERIFIED_BUSINESS"
    assert verdict_info["verdict"] != "KNOWN_SCAM"
    assert "Fresh Bakes" in verdict_info["business_name"]

def test_scenario_3_twenty_two_accounts_same_wifi(db):
    """
    TEST 3: Twenty-two suspicious accounts report the same identifier from one IP prefix.
    Expected: System detects suspicious independence patterns & does not reach KNOWN_SCAM.
    """
    engine = TrustEngine()
    phone = "+91 98765 00003"
    ntype, nval = normalize_identifier("phone", phone)

    reports = []
    for i in range(22):
        rep = Report(
            report_id=f"rep_wifi_{i}",
            case_id="case_wifi",
            occurred_at=datetime.now(timezone.utc) - timedelta(minutes=i * 2),
            reporter_id=f"r_fake_acc_{i}",
            ip_prefix="192.168.1",  # Exactly same subnet for all 22 accounts
            channel="Phone call",
            scam_type="job-offer",
            identifier_type=ntype,
            identifier_value=phone,
            normalized_value=nval,
            masked_display_value="98XXXXX003",
            pincode="560102",
            is_accepted=True,
            trust_score=2.5
        )
        db.add(rep)
        reports.append(rep)
    db.commit()

    # Corroboration analyzer check
    corr = calculate_independent_corroboration(nval, reports)
    assert corr.distinct_ip_prefixes == 1
    assert corr.distinct_reporters == 22
    assert corr.independence_confidence_score < 0.50
    assert corr.coordinated_signals_detected is True

    verdict_info = engine.compute_identifier_verdict(db, ntype, nval)
    assert verdict_info["verdict"] != "KNOWN_SCAM"
    assert verdict_info["verdict"] == "SUSPICIOUS"

def test_scenario_4_five_independent_users_genuine_scam(db):
    """
    TEST 4: Five independent users submit meaningful complaints about a genuine scam.
    Expected: Credibility and corroboration increase significantly, reaching KNOWN_SCAM.
    """
    engine = TrustEngine()
    phone = "+91 98765 00004"
    ntype, nval = normalize_identifier("phone", phone)

    reporters_data = [
        ("r_victim_1", "14.139.1", "560102", "FedEx courier drug parcel digital arrest call demanding ₹50,000"),
        ("r_victim_2", "49.207.2", "110001", "CBI imposter video call in police uniform threatening arrest"),
        ("r_victim_3", "157.48.3", "400001", "Video call claiming illegal passport found in parcel to Taiwan"),
        ("r_victim_4", "182.73.4", "600001", "Caller posed as Mumbai police officer demanding verification deposit"),
        ("r_victim_5", "103.21.5", "500001", "Threatened me with arrest warrant if I hung up Skype call")
    ]

    for idx, (rep_id, ip, pin, narrative) in enumerate(reporters_data):
        rep = Report(
            report_id=f"rep_genuine_{idx}",
            case_id="case_genuine",
            occurred_at=datetime.now(timezone.utc) - timedelta(hours=idx * 6),
            reporter_id=rep_id,
            ip_prefix=ip,
            channel="Phone call",
            scam_type="digital-arrest",
            identifier_type=ntype,
            identifier_value=phone,
            normalized_value=nval,
            masked_display_value=nval,
            pincode=pin,
            note=narrative,
            is_accepted=True,
            trust_score=8.0
        )
        db.add(rep)
    db.commit()

    verdict_info = engine.compute_identifier_verdict(db, ntype, nval)
    assert verdict_info["distinct_reporters"] == 5
    assert verdict_info["verdict"] == "KNOWN_SCAM"
    assert verdict_info["rank"] == "MOST_LIKELY_SCAM"

def test_scenario_5_genuine_scam_reporting_spike(db):
    """
    TEST 5: A genuine scam receives many independent reports within a short time.
    Expected: The reporting spike must NOT automatically cause rejection.
    """
    engine = TrustEngine()
    phone = "+91 98765 00005"
    ntype, nval = normalize_identifier("phone", phone)

    spike_time = datetime.now(timezone.utc)
    reports = []
    # 8 reports in 10 minutes, but from distinct subnets and pincodes
    for i in range(8):
        rep = Report(
            report_id=f"rep_spike_{i}",
            case_id="case_spike",
            occurred_at=spike_time - timedelta(minutes=i),
            reporter_id=f"r_independent_{i}",
            ip_prefix=f"49.207.{i}",  # Diverse subnets
            channel="Phone call",
            scam_type="digital-arrest",
            identifier_type=ntype,
            identifier_value=phone,
            normalized_value=nval,
            masked_display_value=nval,
            pincode=f"56000{i+1}",    # Diverse areas
            is_accepted=True,
            trust_score=7.5,
            note=f"Victim {i} targeted by digital arrest phone caller"
        )
        db.add(rep)
        reports.append(rep)
    db.commit()

    # Abuse analysis should recognize genuine spike
    abuse_eval = detect_abuse_patterns(
        identifier=nval,
        incoming_reporter_id="r_independent_new",
        incoming_ip_prefix="157.48.9",
        incoming_note="New distinct victim report",
        incoming_timestamp=spike_time,
        existing_reports=reports
    )
    assert abuse_eval.is_genuine_spike is True
    assert abuse_eval.is_report_bombing is False

    verdict_info = engine.compute_identifier_verdict(db, ntype, nval)
    assert verdict_info["verdict"] == "KNOWN_SCAM"
    assert verdict_info["accepted_report_count"] == 8

def test_scenario_6_junk_identifier_rejected():
    """
    TEST 6: A user submits a junk identifier such as 12345.
    Expected: Normalization raises NormalizationError (HTTP 400 rejection).
    """
    with pytest.raises(NormalizationError):
        normalize_identifier("phone", "12345")

    with pytest.raises(NormalizationError):
        normalize_identifier("phone", "abc")

    with pytest.raises(NormalizationError):
        normalize_identifier("upi", "invalid_handle_without_at_symbol")

    with pytest.raises(NormalizationError):
        normalize_identifier("url", "not a domain")

def test_scenario_7_complaint_no_evidence_not_fake(db):
    """
    TEST 7: A complaint contains no screenshot or supporting evidence.
    Expected: Low confidence may be assigned, but it must NOT automatically be classified as fake.
    """
    engine = TrustEngine()
    phone = "+91 98765 00007"
    ntype, nval = normalize_identifier("phone", phone)

    eval_res = engine.evaluate_incoming_report(
        db=db,
        normalized_type=ntype,
        normalized_value=nval,
        reporter_id="r_genuine_victim_no_screenshot",
        ip_prefix="103.21.58",
        amount_lost_inr=0.0,
        payment_screenshot=None,
        communication_screenshot=None,
        note="Received a threatening phone call but I did not take a screenshot."
    )

    # Must be accepted into unverified queue, NEVER rejected as fake!
    assert eval_res["is_accepted"] is True
    assert eval_res["trust_rank"] == "UNVERIFIED"
    assert eval_res["internal_assessment"] == "LOW_CONFIDENCE"
    assert eval_res["credibility_score"] >= 20.0
    assert eval_res["abuse_risk_score"] < 40.0

def test_scenario_8_verified_business_precedence(db):
    """
    TEST 8: A verified business receives multiple reports.
    Expected: VERIFIED_BUSINESS takes precedence over reports.
    """
    engine = TrustEngine()
    # Official National Cybercrime Helpline
    helpline = "1930"
    ntype, nval = normalize_identifier("phone", helpline)

    for i in range(10):
        rep = Report(
            report_id=f"rep_hl_{i}",
            case_id="case_hl",
            occurred_at=datetime.now(timezone.utc),
            reporter_id=f"r_confused_{i}",
            ip_prefix=f"14.139.{i}",
            channel="Phone call",
            scam_type="otp-call",
            identifier_type=ntype,
            identifier_value=helpline,
            normalized_value=nval,
            masked_display_value=helpline,
            pincode="110001",
            is_accepted=True
        )
        db.add(rep)
    db.commit()

    verdict_info = engine.compute_identifier_verdict(db, ntype, nval)
    assert verdict_info["verdict"] == "VERIFIED_BUSINESS"
    assert verdict_info["rank"] == "VERIFIED_BUSINESS"
    assert verdict_info["is_verified"] is True
    assert "Cybercrime" in verdict_info["business_name"]

def test_scenario_9_business_submits_dispute(db):
    """
    TEST 9: A business submits a dispute.
    Expected: Identifier is placed under review and cannot show KNOWN_SCAM during review.
    """
    engine = TrustEngine()
    phone = "+91 98765 00009"
    ntype, nval = normalize_identifier("phone", phone)

    # 5 independent reports exist
    for i in range(5):
        rep = Report(
            report_id=f"rep_biz_{i}",
            case_id="case_biz",
            occurred_at=datetime.now(timezone.utc),
            reporter_id=f"r_rep_{i}",
            ip_prefix=f"14.139.{i}",
            channel="Phone call",
            scam_type="fake-customer-care",
            identifier_type=ntype,
            identifier_value=phone,
            normalized_value=nval,
            masked_display_value=nval,
            pincode="560001",
            is_accepted=True,
            trust_score=8.0
        )
        db.add(rep)
    db.commit()

    # File a dispute
    chal = Challenge(
        challenge_id="chal_legit_009",
        identifier_type=ntype,
        identifier_value=phone,
        normalized_value=nval,
        claimant_name="Tech Care Pvt Ltd",
        contact_email="admin@techcare.in",
        proof_note="Certificate of incorporation and telecom registry attached.",
        status="under_review"
    )
    db.add(chal)
    db.commit()

    verdict_info = engine.compute_identifier_verdict(db, ntype, nval)
    assert verdict_info["is_challenged"] is True
    assert verdict_info["verdict"] != "KNOWN_SCAM"
    assert verdict_info["verdict"] == "SUSPICIOUS"

def test_scenario_10_multiple_phone_formats_resolve_identical():
    """
    TEST 10: The same phone number is entered in multiple formats.
    Expected: All formats resolve to the exact same normalized identifier (+919876543210).
    """
    formats = [
        "+91 98765 43210",
        "9876543210",
        "09876543210",
        "+91-98765-43210",
        "919876543210",
        "(+91) 98765 43210",
        "  +91 9876543210  "
    ]
    expected = "+919876543210"

    for raw in formats:
        ntype, nval = normalize_identifier("phone", raw)
        assert ntype == "phone"
        assert nval == expected

def test_calculate_trust_score_weights():
    """
    Unit test for calculate_trust_score function validating the 100-point formula:
    Evidence: 30, Corroboration: 25, Description: 15, Reporter: 15, Behavior: 15.
    """
    cfg = VerificationConfig()
    assert cfg.evidence_weight + cfg.corroboration_weight + cfg.description_weight + cfg.reporter_weight + cfg.behavior_weight == 100.0

    # Perfect credible report
    res = calculate_trust_score(
        report={"identifier_type": "phone", "identifier_value": "+919876543210", "note": "Detailed digital arrest scam"},
        evidence={"quality_score": 30.0, "has_evidence": True, "amount_match_status": "MATCH", "call_log_match_status": "MATCH"},
        reporter_history={"reliability_score": 15.0, "is_new_reporter": False, "reputation_tier": "ESTABLISHED"},
        corroboration={"corroboration_score": 25.0, "distinct_reporters": 4, "distinct_ip_prefixes": 3, "reason_codes": []},
        behavior={"abuse_risk_score": 0.0, "is_burst_anomaly": False, "is_genuine_spike": False, "reasons": []},
        nlp_analysis={"completeness_score": 15.0, "contradictions": [], "is_template_or_copy": False}
    )
    assert res.credibility_score == 100.0
    assert res.abuse_risk_score == 0.0
    assert res.confidence_level == "HIGH"
    assert res.assessment == "CREDIBLE"

def test_nlp_scam_pattern_detection():
    """Verify NLP correctly identifies scam types and extracts keywords."""
    nlp = analyze_complaint_description(
        description="Received a video call from someone in police uniform claiming to be CBI. They said drugs were found in my FedEx parcel and threatened digital arrest.",
        reported_scam_type="digital-arrest"
    )
    assert nlp.detected_category == "digital-arrest"
    assert "cbi" in nlp.detected_keywords or "police" in nlp.detected_keywords
    assert nlp.has_meaningful_details is True
    assert nlp.completeness_score >= 12.0

def test_reused_utr_across_reporters_flagged(db):
    """Verify a reused 12-digit UTR receipt is caught as duplicate/stolen."""
    utr = "987654321099"
    # First report with UTR
    r1 = Report(
        report_id="rep_orig_utr",
        case_id="case_1",
        occurred_at=datetime.now(timezone.utc),
        reporter_id="r_alice",
        ip_prefix="103.1.1",
        channel="Phone call",
        scam_type="upi-refund-qr",
        identifier_type="phone",
        identifier_value="+919876500001",
        normalized_value="+919876500001",
        masked_display_value="98XXXXX001",
        pincode="560102",
        extracted_utr=utr,
        is_accepted=True
    )
    db.add(r1)
    db.commit()

    # Second report by a different user reusing the exact same UTR
    ev = analyze_evidence(
        db=db,
        payment_screenshot=f"receipt with UTR {utr}",
        communication_screenshot=None,
        claimed_amount=500.0,
        reported_identifier_value="+919876500002",
        reported_identifier_type="phone",
        reported_scam_type="upi-refund-qr",
        current_reporter_id="r_bob"
    )
    assert ev.is_utr_reused is True
    assert ev.verification_status == "SUSPICIOUS_TAMPERED"
    assert ev.reused_prior_report_id == "rep_orig_utr"
