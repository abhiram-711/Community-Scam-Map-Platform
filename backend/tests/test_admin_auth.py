"""
Unit tests for Admin & Moderator Gmail OTP 2FA Authentication.
Verifies OTP dispatch, validation, session token issuance, and expiration.
"""
import pytest
from backend.app.routes.admin import (
    send_admin_otp,
    verify_admin_otp,
    check_admin_session,
    logout_admin_session,
    SendOTPRequest,
    VerifyOTPRequest,
    _OTP_STORE,
    _ACTIVE_SESSIONS
)
from fastapi import HTTPException
from unittest.mock import MagicMock

def test_send_otp_success():
    req = SendOTPRequest(email="admin@gmail.com")
    res = send_admin_otp(req)
    assert res["ok"] is True
    assert res["email"] == "admin@gmail.com"
    assert len(res["dev_otp"]) == 6
    assert res["expires_in_seconds"] == 300
    assert "admin@gmail.com" in _OTP_STORE


def test_send_otp_custom_gmail():
    req = SendOTPRequest(email="investigator.officer@gmail.com")
    res = send_admin_otp(req)
    assert res["ok"] is True
    assert res["email"] == "investigator.officer@gmail.com"
    assert len(res["dev_otp"]) == 6


def test_send_otp_invalid_email_format():
    req = SendOTPRequest(email="invalid_no_at_sign")
    with pytest.raises(HTTPException) as exc_info:
        send_admin_otp(req)
    assert exc_info.value.status_code == 400


def test_verify_otp_success():
    email = "moderator@gmail.com"
    send_res = send_admin_otp(SendOTPRequest(email=email))
    otp = send_res["dev_otp"]

    verify_res = verify_admin_otp(VerifyOTPRequest(email=email, otp=otp))
    assert verify_res["ok"] is True
    assert "token" in verify_res
    assert verify_res["token"].startswith("mod_sec_")
    assert verify_res["email"] == email
    assert verify_res["role"] == "moderator_admin"


def test_verify_otp_wrong_code():
    email = "abhir@gmail.com"
    send_admin_otp(SendOTPRequest(email=email))

    with pytest.raises(HTTPException) as exc_info:
        verify_admin_otp(VerifyOTPRequest(email=email, otp="000000"))
    assert exc_info.value.status_code == 401


def test_verify_otp_missing_request():
    with pytest.raises(HTTPException) as exc_info:
        verify_admin_otp(VerifyOTPRequest(email="unknown_nonexistent@gmail.com", otp="123456"))
    assert exc_info.value.status_code == 400


def test_check_session_and_logout():
    email = "admin@gmail.com"
    send_res = send_admin_otp(SendOTPRequest(email=email))
    otp = send_res["dev_otp"]
    verify_res = verify_admin_otp(VerifyOTPRequest(email=email, otp=otp))
    token = verify_res["token"]

    # Mock Request with Bearer header
    mock_req = MagicMock()
    mock_req.headers = {"Authorization": f"Bearer {token}"}

    me_res = check_admin_session(mock_req)
    assert me_res["authenticated"] is True
    assert me_res["email"] == email

    # Logout
    logout_res = logout_admin_session(mock_req)
    assert logout_res["ok"] is True

    # Re-check session after logout
    after_me_res = check_admin_session(mock_req)
    assert after_me_res["authenticated"] is False
