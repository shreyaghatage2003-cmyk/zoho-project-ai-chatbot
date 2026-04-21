from datetime import datetime, timedelta
from urllib.parse import urlencode, quote
import httpx
from backend.config import Settings

SCOPES = " ".join([
    "ZohoProjects.portals.READ",
    "ZohoProjects.projects.READ",
    "ZohoProjects.tasks.READ",
    "ZohoProjects.tasks.CREATE",
    "ZohoProjects.tasks.UPDATE",
    "ZohoProjects.tasks.DELETE",
    "ZohoProjects.users.READ",
])


def get_authorization_url(settings: Settings, state: str = "") -> str:
    # Build params manually — Zoho is strict about scope encoding
    params = {
        "response_type": "code",
        "client_id": settings.zoho_client_id,
        "scope": SCOPES,
        "redirect_uri": settings.zoho_redirect_uri,
        "access_type": "offline",
        "prompt": "consent",
    }
    if state:
        params["state"] = state
    # Use quote_via=quote so spaces become %20, not +, and commas stay as-is
    query = urlencode(params, quote_via=quote)
    return f"{settings.zoho_accounts_url}/oauth/v2/auth?{query}"


async def exchange_code_for_tokens(code: str, settings: Settings) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            f"{settings.zoho_accounts_url}/oauth/v2/token",
            data={
                "grant_type": "authorization_code",
                "client_id": settings.zoho_client_id,
                "client_secret": settings.zoho_client_secret,
                "redirect_uri": settings.zoho_redirect_uri,
                "code": code,
            },
        )
        resp.raise_for_status()
        return resp.json()


async def get_zoho_user_info(access_token: str, settings: Settings) -> dict:
    """Try both Zoho userinfo endpoints — different DCs use different paths."""
    headers = {"Authorization": f"Zoho-oauthtoken {access_token}"}
    async with httpx.AsyncClient(timeout=15) as client:
        for path in ("/oauth/user/info", "/oauth/v2/userinfo"):
            try:
                resp = await client.get(
                    f"{settings.zoho_accounts_url}{path}",
                    headers=headers,
                )
                if resp.status_code == 200:
                    return resp.json()
            except Exception:
                continue
    return {}


def token_expiry(expires_in: int) -> datetime:
    return datetime.utcnow() + timedelta(seconds=int(expires_in))
