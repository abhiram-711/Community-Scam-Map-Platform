import pytest
from backend.app.trust_engine import TrustEngine
from backend.app.database import SessionLocal, init_db

@pytest.fixture
def test_db():
    init_db()
    db = SessionLocal()
    yield db
    db.close()

def test_call_log_matching_bonus(test_db):
    """
    Test that uploading a call log screenshot with a phone number MATCHING
    the reported identifier gives a +1.0 trust score bonus.
    """
    engine = TrustEngine()
    test_phone = "+919777700011"
    
    # Upload call log with matching phone 9777700011 in metadata/filename
    res = engine.evaluate_incoming_report(
        db=test_db,
        normalized_type="phone",
        normalized_value=test_phone,
        reporter_id="r_test_call_match_fresh",
        ip_prefix="103.1.1",
        communication_screenshot="data:image/png;filename=call_log_9777700011.png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
        note="Call received" # < 30 chars so no quality note bonus
    )

    assert res["call_log_match"] == "MATCH"
    assert any("+1.0: Call log screenshot phone number matches reported identifier" in item for item in res["score_breakdown"])
    # Base screenshot (+2.5) + Call log match (+1.0) = 3.5
    assert res["trust_score"] == 3.5
    assert res["is_accepted"] is True
    assert res["trust_rank"] == "UNVERIFIED"

def test_call_log_mismatch_penalty(test_db):
    """
    Test that uploading a call log screenshot with a phone number MISMATCHING
    the reported identifier penalizes the report by -1.0 point.
    """
    engine = TrustEngine()
    test_phone = "+919777700022"
    
    # Upload call log with a DIFFERENT phone number 9123456789
    res = engine.evaluate_incoming_report(
        db=test_db,
        normalized_type="phone",
        normalized_value=test_phone,
        reporter_id="r_test_call_mismatch_fresh",
        ip_prefix="103.1.2",
        communication_screenshot="data:image/png;filename=call_log_9123456789.png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
        note="Call received" # < 30 chars so no quality note bonus
    )

    assert res["call_log_match"] == "MISMATCH"
    assert any("-1.0: Call log screenshot phone number mismatch" in item for item in res["score_breakdown"])
    # Base screenshot (+2.5) - Call log mismatch (-1.0) = 1.5 -> Score < 2.5 leads to auto-rejection!
    assert res["trust_score"] == 1.5
    assert res["is_accepted"] is False
    assert res["trust_rank"] == "REJECTED"
