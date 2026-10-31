"""
Unit tests for identifier normalization and masking rules.
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
from backend.app.normalization import (
    normalize_phone,
    normalize_upi,
    normalize_url,
    normalize_sender_id,
    normalize_identifier,
    mask_identifier,
    NormalizationError
)

def test_phone_normalization_variants():
    expected = "+919876543210"
    assert normalize_phone("+91 98765 43210") == expected
    assert normalize_phone("09876543210") == expected
    assert normalize_phone("98765-43210") == expected
    assert normalize_phone("919876543210") == expected
    assert normalize_phone("+919876543210") == expected
    assert normalize_phone("9876543210") == expected

def test_helplines_and_toll_free():
    assert normalize_phone("1930") == "1930"
    assert normalize_phone("1909") == "1909"
    assert normalize_phone("1800 1600") == "18001600"
    assert normalize_phone("1860 419 5555") == "18604195555"

def test_invalid_phone_rejected():
    with pytest.raises(NormalizationError):
        normalize_phone("12345")
    with pytest.raises(NormalizationError):
        normalize_phone("notanumber")
    with pytest.raises(NormalizationError):
        normalize_phone("")

def test_upi_normalization():
    assert normalize_upi("Ravi12@OKAXIS") == "ravi12@okaxis"
    assert normalize_upi(" freshbakes@OKAXIS ") == "freshbakes@okaxis"
    assert normalize_upi("user.name123@icici") == "user.name123@icici"

def test_invalid_upi_rejected():
    with pytest.raises(NormalizationError):
        normalize_upi("invalidupi")
    with pytest.raises(NormalizationError):
        normalize_upi("@axis")
    with pytest.raises(NormalizationError):
        normalize_upi("user@")

def test_url_normalization():
    assert normalize_url("http://www.sbi-kyc.in/pay?utm=sms") == "https://sbi-kyc.in/pay"
    assert normalize_url("https://www.cybercrime.gov.in/") == "https://cybercrime.gov.in"
    assert normalize_url("sancharsaathi.gov.in/test#frag") == "https://sancharsaathi.gov.in/test"

def test_invalid_url_rejected():
    with pytest.raises(NormalizationError):
        normalize_url("justtext")
    with pytest.raises(NormalizationError):
        normalize_url("")
    with pytest.raises(NormalizationError):
        normalize_url("https://example.com:99999")

def test_sender_id_normalization():
    assert normalize_sender_id("VM-HDFCBK") == "HDFCBK"
    assert normalize_sender_id("AD-HDFCBK") == "HDFCBK"
    assert normalize_sender_id("HDFCBK") == "HDFCBK"
    assert normalize_sender_id("adhdfcbk") == "HDFCBK"

def test_invalid_sender_id_rejected():
    with pytest.raises(NormalizationError):
        normalize_sender_id("SHORT")
    with pytest.raises(NormalizationError):
        normalize_sender_id("TOOLONGSENDER")

def test_privacy_masking():
    # Masked when < 3 reporters
    assert mask_identifier("phone", "+919876543210", 1) == "98XXXXX210"
    assert mask_identifier("phone", "+919876543210", 2) == "98XXXXX210"
    # Unmasked when >= 3
    assert mask_identifier("phone", "+919876543210", 3) == "+919876543210"

    assert mask_identifier("upi", "ravi12@okaxis", 1) == "r***@okaxis"
    assert mask_identifier("upi", "ravi12@okaxis", 3) == "ravi12@okaxis"

    assert mask_identifier("url", "https://sbi-kyc.in/pay", 1) == "sbi***.in/..."
    assert mask_identifier("url", "https://sbi-kyc.in/pay", 3) == "https://sbi-kyc.in/pay"

    assert mask_identifier("sender_id", "HDFCBK", 1) == "HD****"
    assert mask_identifier("sender_id", "HDFCBK", 3) == "HDFCBK"
