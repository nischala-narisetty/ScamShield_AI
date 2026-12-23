import pytest

from app.services.message_analyzer import analyze_message
from app.services.chat_service import handle_chat


@pytest.mark.asyncio
async def test_roman_telugu_kyc_scam_high_risk():
    msg = (
        "Mee bank account ivala block avuthundi. KYC update cheyyakapothe account close. "
        "Ee link click chesi OTP enter cheyyandi https://sbi.co.in.fake-login.com"
    )
    res = await analyze_message(msg)
    assert res.risk_level == "HIGH RISK"
    assert res.risk_score >= 60
    assert len(res.indicators) >= 2
    assert len(res.tactics) >= 2
    assert len(res.extracted_urls) == 1
    assert res.extracted_urls[0].actual_domain == "fake-login.com"
    assert res.explanation_te


@pytest.mark.asyncio
async def test_telugu_script_scam_detected():
    msg = "మీ బ్యాంక్ ఖాతా ఈరోజే బ్లాక్ అవుతుంది. వెంటనే KYC అప్‌డేట్ చేయకపోతే ఖాతా మూసివేయబడుతుంది. ఈ లింక్ క్లిక్ చేసి OTP నమోదు చేయండి http://sbi-kyc-help.xyz"
    res = await analyze_message(msg)
    assert res.risk_level == "HIGH RISK"
    assert "Telugu" in res.detected_language


@pytest.mark.asyncio
async def test_legitimate_otp_warning_not_flagged_high_risk():
    msg = "Your OTP for login is 482910. Do not share this OTP with anyone including bank staff. Valid for 10 minutes."
    res = await analyze_message(msg)
    assert res.risk_level == "LOW RISK"
    assert "No major scam indicators detected" in res.classification


@pytest.mark.asyncio
async def test_legitimate_roman_telugu_chat():
    msg = "Hi bro, ivala evening 5 ki tea ki kaluddam aa? Nenu college gate deggara unta."
    res = await analyze_message(msg)
    assert res.risk_level == "LOW RISK"


@pytest.mark.asyncio
async def test_chat_fraud_reporting_includes_1930():
    res = await handle_chat("I lost money to a scam. What should I do immediately?", mode="safety")
    assert "1930" in res.assistant_response
    assert "cybercrime.gov.in" in res.assistant_response
    assert res.response_type in ("local-safety-fallback", "llm")


@pytest.mark.asyncio
async def test_chat_link_verification_mode():
    res = await handle_chat("Can I trust https://sbi.co.in.fake-login.com ?", mode="link")
    assert res.structured_link_report is not None
    assert res.structured_link_report["actual_domain"] == "fake-login.com"


@pytest.mark.asyncio
async def test_chat_analyzes_new_message_even_with_previous_context():
    stale_ctx = {"risk_level": "LOW RISK", "scam_category": "None detected", "explanation": "Old scan"}
    res = await handle_chat(
        "Mee bank account ivala block avuthundi. KYC update chesi OTP enter cheyyandi http://sbi-kyc.xyz",
        mode="safety",
        scan_context=stale_ctx,
    )
    assert "HIGH RISK" in res.assistant_response or "SUSPICIOUS" in res.assistant_response
    assert "Old scan" not in res.assistant_response
