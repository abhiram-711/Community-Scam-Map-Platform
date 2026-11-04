"""
Synchronous Unit tests for Admin & Moderator Access Control and Gmail OTP 2FA Authentication.
Strictly verifies:
1. Root Super Admin (abhirammaheshwarapu6@gmail.com) can request OTP and authenticate.
2. Unauthorized emails receive 403 Forbidden with clean failure message, and are captured into DB.
3. Multiple failed attempts increment the attempts count.
4. Super Admin can view, approve, reject, and revoke access requests.
5. Approved emails can then receive OTP and log in.
6. Session token verification, role permissions, and logout.
"""
import pytest
from unittest.mock import MagicMock
from fastapi import HTTPException

from backend.app.database import SessionLocal, init_db
from backend.app.models import AdminAccessRequest
from backend.app.routes.admin import (
    SUPER_ADMIN_EMAIL,
    SendOTPRequest,
    VerifyOTPRequest,
    AccessActionRequest,
    AddAdminRequest,
    send_admin_otp,
    verify_admin_otp,
    check_admin_session,
    logout_admin_session,
    list_admin_access_requests,
    take_access_request_action,
    pre_approve_admin_email,
    _OTP_STORE,
    _ACTIVE_SESSIONS
)

@pytest.fixture(autouse=True)
def setup_clean_db():
    """Reset database and in-memory caches before each test."""
    init_db()
    db = SessionLocal()
    db.query(AdminAccessRequest).delete()
    db.commit()
    _OTP_STORE.clear()
    _ACTIVE_SESSIONS.clear()
    yield db
    db.close()

def make_auth_request(token: str):
    """Helper to mock FastAPI Request with Authorization header."""
    req = MagicMock()
    req.headers = {"Authorization": f"Bearer {token}"}
    return req

def test_root_super_admin_login(setup_clean_db):
    """Root super admin can always generate OTP and authenticate."""
    db = setup_clean_db
    
    # 1. Send OTP
    send_res = send_admin_otp(SendOTPRequest(email=SUPER_ADMIN_EMAIL), db)
    assert send_res["ok"] is True
    assert send_res["email"] == SUPER_ADMIN_EMAIL
    assert len(send_res["dev_otp"]) == 6
    otp = send_res["dev_otp"]

    # 2. Verify OTP
    v_res = verify_admin_otp(VerifyOTPRequest(email=SUPER_ADMIN_EMAIL, otp=otp), db)
    assert v_res["ok"] is True
    assert v_res["is_super_admin"] is True
    token = v_res["token"]
    assert token.startswith("mod_sec_")

    # 3. Check Session
    req = make_auth_request(token)
    me = check_admin_session(req)
    assert me["authenticated"] is True
    assert me["is_super_admin"] is True
    assert me["email"] == SUPER_ADMIN_EMAIL

def test_unauthorized_email_blocked_and_captured(setup_clean_db):
    """Unauthorized email is rejected with 403 and logged in database."""
    db = setup_clean_db
    stranger = "unauthorized_tester@gmail.com"

    with pytest.raises(HTTPException) as exc_info:
        send_admin_otp(SendOTPRequest(email=stranger), db)
    
    assert exc_info.value.status_code == 403
    assert "Login failed" in exc_info.value.detail["error"]

    # Verify captured in database
    rec = db.query(AdminAccessRequest).filter(AdminAccessRequest.email == stranger).first()
    assert rec is not None
    assert rec.status == "pending"
    assert rec.attempts_count == 1

    # Second attempt increments count
    with pytest.raises(HTTPException):
        send_admin_otp(SendOTPRequest(email=stranger), db)
    
    db.refresh(rec)
    assert rec.attempts_count == 2

def test_super_admin_approves_unauthorized_user(setup_clean_db):
    """Super Admin approves unauthorized email; the approved user can then sign in."""
    db = setup_clean_db
    user_email = "new_moderator@gmail.com"

    # User attempts and fails
    with pytest.raises(HTTPException):
        send_admin_otp(SendOTPRequest(email=user_email), db)

    # Super admin authenticates
    admin_send = send_admin_otp(SendOTPRequest(email=SUPER_ADMIN_EMAIL), db)
    admin_v = verify_admin_otp(VerifyOTPRequest(email=SUPER_ADMIN_EMAIL, otp=admin_send["dev_otp"]), db)
    admin_token = admin_v["token"]
    admin_req = make_auth_request(admin_token)

    # Super admin lists requests
    requests_list = list_admin_access_requests(admin_req, db)
    target_req = next((r for r in requests_list["requests"] if r["email"] == user_email), None)
    assert target_req is not None
    assert target_req["status"] == "pending"

    # Super admin approves
    act_res = take_access_request_action(target_req["id"], AccessActionRequest(action="approve"), admin_req, db)
    assert act_res["ok"] is True
    assert act_res["status"] == "approved"

    # Now the approved user can send OTP!
    user_send = send_admin_otp(SendOTPRequest(email=user_email), db)
    assert user_send["ok"] is True
    user_otp = user_send["dev_otp"]

    # User verifies OTP
    user_v = verify_admin_otp(VerifyOTPRequest(email=user_email, otp=user_otp), db)
    assert user_v["ok"] is True
    assert user_v["is_super_admin"] is False
    assert user_v["role"] == "moderator"

def test_pre_authorize_admin_email(setup_clean_db):
    """Super admin directly pre-authorizes an email without them attempting first."""
    db = setup_clean_db
    new_member = "invited_admin@gmail.com"

    admin_send = send_admin_otp(SendOTPRequest(email=SUPER_ADMIN_EMAIL), db)
    admin_v = verify_admin_otp(VerifyOTPRequest(email=SUPER_ADMIN_EMAIL, otp=admin_send["dev_otp"]), db)
    admin_req = make_auth_request(admin_v["token"])

    add_res = pre_approve_admin_email(AddAdminRequest(email=new_member, role="moderator"), admin_req, db)
    assert add_res["ok"] is True

    # Invited user can immediately request OTP
    member_send = send_admin_otp(SendOTPRequest(email=new_member), db)
    assert member_send["ok"] is True
    assert len(member_send["dev_otp"]) == 6

def test_invalid_otp_code(setup_clean_db):
    """Incorrect OTP returns 401 Unauthorized."""
    db = setup_clean_db
    send_admin_otp(SendOTPRequest(email=SUPER_ADMIN_EMAIL), db)

    with pytest.raises(HTTPException) as exc:
        verify_admin_otp(VerifyOTPRequest(email=SUPER_ADMIN_EMAIL, otp="000000"), db)
    assert exc.value.status_code == 401

def test_logout_session(setup_clean_db):
    """Logout invalidates session token."""
    db = setup_clean_db
    send_res = send_admin_otp(SendOTPRequest(email=SUPER_ADMIN_EMAIL), db)
    v_res = verify_admin_otp(VerifyOTPRequest(email=SUPER_ADMIN_EMAIL, otp=send_res["dev_otp"]), db)
    token = v_res["token"]
    req = make_auth_request(token)

    assert check_admin_session(req)["authenticated"] is True
    logout_res = logout_admin_session(req)
    assert logout_res["ok"] is True
    assert check_admin_session(req)["authenticated"] is False

def test_reject_and_revoke_access(setup_clean_db):
    """Super Admin can reject a request or revoke an approved admin."""
    db = setup_clean_db
    user_email = "suspicious_candidate@gmail.com"

    # User attempts and fails
    with pytest.raises(HTTPException):
        send_admin_otp(SendOTPRequest(email=user_email), db)

    # Super Admin logs in
    admin_send = send_admin_otp(SendOTPRequest(email=SUPER_ADMIN_EMAIL), db)
    admin_v = verify_admin_otp(VerifyOTPRequest(email=SUPER_ADMIN_EMAIL, otp=admin_send["dev_otp"]), db)
    admin_req = make_auth_request(admin_v["token"])

    # Reject request
    reqs = list_admin_access_requests(admin_req, db)["requests"]
    target = next(r for r in reqs if r["email"] == user_email)
    reject_res = take_access_request_action(target["id"], AccessActionRequest(action="reject"), admin_req, db)
    assert reject_res["status"] == "rejected"

    # User still cannot log in
    with pytest.raises(HTTPException) as exc:
        send_admin_otp(SendOTPRequest(email=user_email), db)
    assert exc.value.status_code == 403

    # Now approve then revoke
    take_access_request_action(target["id"], AccessActionRequest(action="approve"), admin_req, db)
    revoke_res = take_access_request_action(target["id"], AccessActionRequest(action="revoke"), admin_req, db)
    assert revoke_res["status"] == "rejected"

    # Once revoked, cannot send OTP
    with pytest.raises(HTTPException) as exc2:
        send_admin_otp(SendOTPRequest(email=user_email), db)
    assert exc2.value.status_code == 403

def test_non_super_admin_forbidden_from_access_management(setup_clean_db):
    """
    Strictly verifies that ONLY abhirammaheshwarapu6@gmail.com can access the
    access management endpoints. Any other approved moderator receives 403 Forbidden.
    """
    db = setup_clean_db
    mod_email = "approved_moderator@gmail.com"

    # 1. Super admin pre-approves moderator
    admin_send = send_admin_otp(SendOTPRequest(email=SUPER_ADMIN_EMAIL), db)
    admin_v = verify_admin_otp(VerifyOTPRequest(email=SUPER_ADMIN_EMAIL, otp=admin_send["dev_otp"]), db)
    admin_req = make_auth_request(admin_v["token"])
    pre_approve_admin_email(AddAdminRequest(email=mod_email, role="moderator"), admin_req, db)

    # 2. Moderator logs in with OTP
    mod_send = send_admin_otp(SendOTPRequest(email=mod_email), db)
    mod_v = verify_admin_otp(VerifyOTPRequest(email=mod_email, otp=mod_send["dev_otp"]), db)
    assert mod_v["is_super_admin"] is False
    mod_req = make_auth_request(mod_v["token"])

    # 3. Moderator tries to access list_admin_access_requests -> 403 Forbidden
    with pytest.raises(HTTPException) as exc1:
        list_admin_access_requests(mod_req, db)
    assert exc1.value.status_code == 403
    assert SUPER_ADMIN_EMAIL in exc1.value.detail["error"]

    # 4. Moderator tries to perform an action on access requests -> 403 Forbidden
    with pytest.raises(HTTPException) as exc2:
        take_access_request_action(1, AccessActionRequest(action="approve"), mod_req, db)
    assert exc2.value.status_code == 403

    # 5. Moderator tries to pre-approve another user -> 403 Forbidden
    with pytest.raises(HTTPException) as exc3:
        pre_approve_admin_email(AddAdminRequest(email="sneaky@gmail.com"), mod_req, db)
    assert exc3.value.status_code == 403

    # 6. Super Admin can access list_admin_access_requests without error
    super_admin_view = list_admin_access_requests(admin_req, db)
    assert super_admin_view["total"] >= 1


