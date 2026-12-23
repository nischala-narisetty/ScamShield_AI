from app.utils.text_preprocessing import (
    detect_language_and_script,
    extract_urls,
    normalize_unicode_and_whitespace,
    preprocess_message,
)


def test_telugu_unicode_detection():
    msg = "మీ బ్యాంక్ ఖాతా ఈరోజే బ్లాక్ అవుతుంది. వెంటనే KYC అప్‌డేట్ చేయండి."
    res = detect_language_and_script(msg)
    assert res["has_telugu"] is True
    assert res["code"] in ("te", "code-mixed")


def test_roman_telugu_detection():
    msg = "Mee bank account ivala block avuthundi. Ee link click chesi OTP cheppandi."
    res = detect_language_and_script(msg)
    assert res["code"] in ("roman-te", "code-mixed")
    assert "mee" in res["roman_hits"]
    assert "ivala" in res["roman_hits"]


def test_code_mixed_detection():
    msg = "URGENT! మీ SBI bank account ఈరోజు suspend అవుతుంది. Please verify immediately."
    res = detect_language_and_script(msg)
    assert res["code"] == "code-mixed"


def test_english_detection():
    msg = "Meeting confirmed for Monday at 11 AM in Conference Room B."
    res = detect_language_and_script(msg)
    assert res["code"] == "en"


def test_zero_width_stripping_and_url_extraction():
    raw = "Click\u200b\u200chere   https://sbi.co.in.fake-login.com/kyc."
    cleaned, removed = normalize_unicode_and_whitespace(raw)
    assert removed == 2
    assert "\u200b" not in cleaned
    urls = extract_urls(cleaned)
    assert urls == ["https://sbi.co.in.fake-login.com/kyc"]


def test_preprocess_preserves_telugu_script():
    msg = "మీ లాగిన్ OTP 739104."
    prep = preprocess_message(msg)
    assert "లాగిన్" in prep.normalized_text


def test_telugu_with_embedded_url_keeps_high_telugu_ratio():
    msg = "మీ బ్యాంక్ ఖాతా బ్లాక్ అవుతుంది http://sbi-kyc-help.xyz"
    res = detect_language_and_script(msg)
    assert res["telugu_ratio"] > 0.85
    assert res["has_telugu"] is True
