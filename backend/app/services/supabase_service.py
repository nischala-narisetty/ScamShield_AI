from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.core.logging import logger


class SupabaseService:
    """
    Lightweight async Supabase REST/Auth client.
    Always passes the user's JWT for table queries so PostgreSQL RLS policies
    are enforced natively by Supabase. The service-role key is used ONLY for
    explicit account deletion via Auth Admin API after verifying the caller's JWT.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def is_configured(self) -> bool:
        return self.settings.supabase_configured

    def _base_url(self) -> str:
        return self.settings.supabase_url.rstrip("/")

    def _user_headers(self, access_token: str) -> Dict[str, str]:
        return {
            "apikey": self.settings.supabase_anon_key,
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }

    async def verify_user(self, access_token: Optional[str]) -> Optional[Dict[str, Any]]:
        if not self.is_configured or not access_token:
            return None
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    f"{self._base_url()}/auth/v1/user",
                    headers={
                        "apikey": self.settings.supabase_anon_key,
                        "Authorization": f"Bearer {access_token}",
                    },
                )
                if resp.status_code == 200:
                    return resp.json()
        except httpx.HTTPError as exc:
            logger.warning("Supabase user verification failed: %s", type(exc).__name__)
        return None

    async def get_profile(self, access_token: str, user_id: str) -> Optional[Dict[str, Any]]:
        if not self.is_configured:
            return None
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    f"{self._base_url()}/rest/v1/profiles",
                    params={"id": f"eq.{user_id}", "select": "*"},
                    headers=self._user_headers(access_token),
                )
                if resp.status_code == 200:
                    rows = resp.json()
                    return rows[0] if rows else None
        except httpx.HTTPError as exc:
            logger.warning("Get profile network error: %s", type(exc).__name__)
        return None

    async def ensure_profile(
        self, access_token: str, user: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Return existing profile, or create own profile row (RLS-protected) if missing."""
        user_id = user.get("id")
        if not self.is_configured or not user_id:
            return None
        existing = await self.get_profile(access_token, user_id)
        if existing:
            return existing
        meta = user.get("user_metadata") or {}
        fallback_name = (
            meta.get("full_name")
            or (user.get("email") or "User").split("@")[0]
        )
        pref_lang = meta.get("preferred_language", "auto")
        if pref_lang not in ("auto", "en", "te", "roman-te", "code-mixed"):
            pref_lang = "auto"
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(
                    f"{self._base_url()}/rest/v1/profiles",
                    headers=self._user_headers(access_token),
                    json={
                        "id": user_id,
                        "full_name": fallback_name,
                        "preferred_language": pref_lang,
                    },
                )
                if resp.status_code in (200, 201):
                    rows = resp.json()
                    return rows[0] if rows else None
        except httpx.HTTPError as exc:
            logger.warning("Ensure profile error: %s", type(exc).__name__)
        return None

    async def update_profile(
        self, access_token: str, user_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        if not self.is_configured or not updates:
            return None
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.patch(
                    f"{self._base_url()}/rest/v1/profiles",
                    params={"id": f"eq.{user_id}"},
                    headers=self._user_headers(access_token),
                    json=updates,
                )
                if resp.status_code in (200, 204):
                    rows = resp.json() if resp.text else []
                    return rows[0] if rows else None
                logger.warning("Profile update failed with status %s", resp.status_code)
        except httpx.HTTPError as exc:
            logger.warning("Update profile network error: %s", type(exc).__name__)
        return None

    async def insert_scan(self, access_token: str, record: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not self.is_configured:
            return None
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(
                    f"{self._base_url()}/rest/v1/scans",
                    headers=self._user_headers(access_token),
                    json=record,
                )
                if resp.status_code in (200, 201):
                    rows = resp.json()
                    return rows[0] if rows else None
                logger.warning("Insert scan returned %s: %s", resp.status_code, resp.text[:200])
        except httpx.HTTPError as exc:
            logger.warning("Insert scan failed: %s", type(exc).__name__)
        return None

    async def list_scans(
        self,
        access_token: str,
        user_id: str,
        limit: int = 100,
        risk_level: Optional[str] = None,
        scan_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if not self.is_configured:
            return []
        params: Dict[str, str] = {
            "user_id": f"eq.{user_id}",
            "order": "created_at.desc",
            "limit": str(min(max(limit, 1), 500)),
        }
        if risk_level:
            params["risk_level"] = f"eq.{risk_level}"
        if scan_type:
            params["scan_type"] = f"eq.{scan_type}"
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    f"{self._base_url()}/rest/v1/scans",
                    params=params,
                    headers=self._user_headers(access_token),
                )
                if resp.status_code == 200:
                    return resp.json()
        except httpx.HTTPError as exc:
            logger.warning("List scans network error: %s", type(exc).__name__)
        return []

    async def delete_scan(self, access_token: str, user_id: str, scan_id: str) -> bool:
        if not self.is_configured:
            return False
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.delete(
                    f"{self._base_url()}/rest/v1/scans",
                    params={"id": f"eq.{scan_id}", "user_id": f"eq.{user_id}"},
                    headers=self._user_headers(access_token),
                )
                if resp.status_code in (200, 204):
                    rows = resp.json() if resp.text else []
                    return bool(rows) or resp.status_code == 204
        except httpx.HTTPError as exc:
            logger.warning("Delete scan network error: %s", type(exc).__name__)
        return False

    async def delete_all_scans(self, access_token: str, user_id: str) -> bool:
        if not self.is_configured:
            return False
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.delete(
                    f"{self._base_url()}/rest/v1/scans",
                    params={"user_id": f"eq.{user_id}"},
                    headers=self._user_headers(access_token),
                )
                return resp.status_code in (200, 204)
        except httpx.HTTPError as exc:
            logger.warning("Delete all scans network error: %s", type(exc).__name__)
        return False

    async def save_report(self, access_token: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not self.is_configured:
            return None
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(
                    f"{self._base_url()}/rest/v1/saved_reports",
                    headers=self._user_headers(access_token),
                    json=payload,
                )
                if resp.status_code in (200, 201):
                    rows = resp.json()
                    return rows[0] if rows else None
        except httpx.HTTPError as exc:
            logger.warning("Save report network error: %s", type(exc).__name__)
        return None

    async def insert_feedback(self, access_token: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not self.is_configured:
            return None
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(
                    f"{self._base_url()}/rest/v1/feedback",
                    headers=self._user_headers(access_token),
                    json=payload,
                )
                if resp.status_code in (200, 201):
                    rows = resp.json()
                    return rows[0] if rows else None
        except httpx.HTTPError as exc:
            logger.warning("Insert feedback network error: %s", type(exc).__name__)
        return None

    async def delete_user_account(self, user_id: str) -> bool:
        """Delete user via Supabase Admin API using backend-only service-role key."""
        if not (self.is_configured and self.settings.supabase_service_role_key.strip()):
            return False
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.delete(
                    f"{self._base_url()}/auth/v1/admin/users/{user_id}",
                    headers={
                        "apikey": self.settings.supabase_service_role_key,
                        "Authorization": f"Bearer {self.settings.supabase_service_role_key}",
                    },
                )
                return resp.status_code in (200, 204)
        except httpx.HTTPError as exc:
            logger.warning("Delete user account network error: %s", type(exc).__name__)
        return False


supabase_service = SupabaseService()
