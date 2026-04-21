from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.db.database import get_db
from backend.db.models import User
from backend.config import get_settings
from backend.auth.middleware import create_session_cookie, get_current_user
from backend.auth.zoho_oauth import (
    get_authorization_url,
    exchange_code_for_tokens,
    get_zoho_user_info,
    token_expiry,
)
from backend.schemas.auth import UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/login")
async def login():
    settings = get_settings()
    return RedirectResponse(url=get_authorization_url(settings))


@router.get("/callback")
async def callback(code: str = "", error: str = "", db: AsyncSession = Depends(get_db)):
    if error:
        raise HTTPException(status_code=400, detail=f"OAuth error: {error}")
    if not code:
        raise HTTPException(status_code=400, detail="Missing authorization code")

    settings = get_settings()

    try:
        token_data = await exchange_code_for_tokens(code, settings)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Token exchange failed: {e}")

    if "error" in token_data:
        raise HTTPException(status_code=400, detail=token_data.get("error_description", token_data["error"]))

    access_token = token_data.get("access_token", "")
    refresh_token = token_data.get("refresh_token", "")
    expires_in = token_data.get("expires_in", 3600)

    user_info = await get_zoho_user_info(access_token, settings)

    # Zoho returns different field names across DCs and endpoints
    zoho_user_id = str(
        user_info.get("ZUID")
        or user_info.get("sub")
        or user_info.get("id")
        or user_info.get("user_id")
        or "unknown"
    )
    email = (
        user_info.get("Email")
        or user_info.get("email")
        or user_info.get("zaaid")
        or f"{zoho_user_id}@zoho.com"
    )
    name = (
        user_info.get("Display_Name")
        or user_info.get("name")
        or user_info.get("full_name")
        or email.split("@")[0]
    )

    result = await db.execute(select(User).where(User.zoho_user_id == zoho_user_id))
    user = result.scalar_one_or_none()

    if user:
        user.access_token = access_token
        if refresh_token:
            user.refresh_token = refresh_token
        user.token_expires_at = token_expiry(expires_in)
        user.name = name
        user.email = email
    else:
        user = User(
            zoho_user_id=zoho_user_id,
            email=email,
            name=name,
            access_token=access_token,
            refresh_token=refresh_token,
            token_expires_at=token_expiry(expires_in),
        )
        db.add(user)

    await db.commit()
    await db.refresh(user)

    session_token = create_session_cookie(user.id)
    response = RedirectResponse(url=f"{settings.frontend_url}/chat")
    response.set_cookie(
        key="session",
        value=session_token,
        httponly=True,
        samesite="lax",
        max_age=86400 * 7,
        path="/",
    )
    return response


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)):
    return user


@router.post("/logout")
async def logout():
    response = JSONResponse({"message": "Logged out"})
    response.delete_cookie("session", path="/")
    return response
