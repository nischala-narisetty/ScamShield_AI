import pytest

from app.core.security import validate_url_for_safe_fetch
from app.services.url_analyzer import analyze_url


@pytest.mark.asyncio
async def test_lookalike_deceptive_subdomain_detected():
    res = await analyze_url("https://sbi.co.in.fake-login.com/update")
    assert res.actual_domain == "fake-login.com"
    assert res.risk_level in ("SUSPICIOUS", "HIGH RISK")
    assert "SBI" in res.impersonated_brands
    assert "fake-login.com" in res.explanation


@pytest.mark.asyncio
async def test_ip_address_url_flagged():
    res = await analyze_url("http://192.168.1.50:8080/yono-login")
    assert res.is_ip_address is True
    assert res.risk_level == "HIGH RISK"
    assert any(i.code == "IP_ADDRESS_HOST" for i in res.indicator_details)


@pytest.mark.asyncio
async def test_shortener_url_flagged():
    res = await analyze_url("https://bit.ly/fakejob99")
    assert res.is_shortener is True
    assert any(i.code == "URL_SHORTENER" for i in res.indicator_details)
    assert res.risk_level in ("SUSPICIOUS", "HIGH RISK")


@pytest.mark.asyncio
async def test_official_domain_low_risk_with_disclaimer():
    res = await analyze_url("https://sbi.co.in")
    assert res.actual_domain == "sbi.co.in"
    assert res.risk_level == "LOW RISK"
    assert "does NOT prove" in res.https_note or "does not guarantee" in res.disclaimer.lower()


@pytest.mark.asyncio
async def test_unverified_reputation_without_api_key():
    res = await analyze_url("https://example.com")
    # Without GOOGLE_SAFE_BROWSING_API_KEY configured in test env, it should never pretend it checked
    assert res.reputation_status in ("Unverified", "No known threat detected", "Reputation service unavailable")


def test_ssrf_blocks_localhost_and_metadata():
    ok_local, _ = validate_url_for_safe_fetch("http://127.0.0.1:8000/secret")
    ok_meta, _ = validate_url_for_safe_fetch("http://169.254.169.254/latest/meta-data/")
    ok_proto, _ = validate_url_for_safe_fetch("file:///etc/passwd")
    assert ok_local is False
    assert ok_meta is False
    assert ok_proto is False


@pytest.mark.asyncio
async def test_leetspeak_brand_lookalike_detected():
    res = await analyze_url("https://sb1-verify.xyz/login")
    assert "SBI" in res.impersonated_brands
    assert res.risk_level in ("SUSPICIOUS", "HIGH RISK")


@pytest.mark.asyncio
async def test_non_web_scheme_flagged():
    res = await analyze_url("ftp://example.com/payload")
    assert any(i.code == "UNUSUAL_SCHEME" for i in res.indicator_details)
