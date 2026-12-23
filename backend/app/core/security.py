import ipaddress
import re
import socket
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional, Tuple
from urllib.parse import urlparse

from fastapi import Header, HTTPException, Request, status

from app.core.config import get_settings
from app.core.logging import logger


# ------------------------------------------------------------------------------
# Lightweight in-memory sliding-window rate limiter (per client IP)
# ------------------------------------------------------------------------------
class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str, limit_per_minute: int) -> bool:
        now = time.monotonic()
        window_start = now - 60.0
        bucket = self._buckets[key]
        while bucket and bucket[0] < window_start:
            bucket.popleft()
        if len(bucket) >= limit_per_minute:
            return False
        bucket.append(now)
        return True


rate_limiter = InMemoryRateLimiter()


def enforce_rate_limit(request: Request) -> None:
    settings = get_settings()
    forwarded = request.headers.get("x-forwarded-for")
    client_ip = (
        forwarded.split(",")[0].strip()
        if forwarded
        else (request.client.host if request.client else "unknown")
    )
    if not rate_limiter.check(client_ip, settings.rate_limit_requests_per_minute):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait a moment and try again.",
        )


# ------------------------------------------------------------------------------
# Sensitive data redaction helper (never log OTPs, PINs, passwords, or Aadhaar)
# ------------------------------------------------------------------------------
_SENSITIVE_PATTERNS = [
    (re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"), "[REDACTED_ID]"),
    (re.compile(r"(?i)(otp|pin|cvv|password|pwd|passcode)\s*[:=\-]?\s*\d{3,8}"), r"\1:[REDACTED]"),
]


def redact_sensitive_for_log(text: str) -> str:
    sanitized = text
    for pattern, repl in _SENSITIVE_PATTERNS:
        sanitized = pattern.sub(repl, sanitized)
    return sanitized[:120]


# ------------------------------------------------------------------------------
# Bearer token extraction
# ------------------------------------------------------------------------------
def extract_bearer_token(authorization: Optional[str] = Header(default=None)) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer" and parts[1].strip():
        return parts[1].strip()
    return None


# ------------------------------------------------------------------------------
# SSRF Protection for optional server-side URL inspection
# ------------------------------------------------------------------------------
_BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata.internal",
}


def is_ip_public(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_url_for_safe_fetch(url: str) -> Tuple[bool, str]:
    """Validate that a URL is safe to fetch without SSRF risks."""
    try:
        parsed = urlparse(url)
    except Exception:
        return False, "Invalid URL format."

    if parsed.scheme.lower() not in ("http", "https"):
        return False, f"Blocked protocol '{parsed.scheme}'. Only HTTP and HTTPS are allowed."

    hostname = (parsed.hostname or "").strip().lower().rstrip(".")
    if not hostname:
        return False, "Missing hostname."

    if hostname in _BLOCKED_HOSTNAMES or hostname.endswith(".local"):
        return False, "Blocked internal or loopback hostname."

    # Check literal IP
    try:
        ip_obj = ipaddress.ip_address(hostname)
        if not is_ip_public(str(ip_obj)):
            return False, "Blocked non-public IP address (private/loopback/metadata)."
        return True, "ok"
    except ValueError:
        pass

    # Resolve DNS and check every returned IP
    try:
        addr_info = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror:
        return False, "Hostname could not be resolved via DNS."
    except Exception as exc:
        logger.warning("DNS validation error: %s", type(exc).__name__)
        return False, "DNS validation failed."

    if not addr_info:
        return False, "No DNS records found for hostname."

    for _, _, _, _, sockaddr in addr_info:
        ip_str = sockaddr[0]
        if not is_ip_public(ip_str):
            return False, "Hostname resolves to a non-public IP address; fetch blocked."

    return True, "ok"
