from fastapi import Request, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from backend.db.database import get_db
from backend.db.models import User
from backend.config import get_settings


def get_serializer():
    settings = get_settings()
    return URLSafeTimedSerializer(settings.secret_key)


async def get_current_user(request: Request, db: AsyncSession = Depends(get_db)) -> User:
    session_token = request.cookies.get("session")
    if not session_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    s = get_serializer()
    try:
        data = s.loads(session_token, max_age=86400 * 7)  # 7 days
        user_id = data.get("user_id")
    except (BadSignature, SignatureExpired):
        raise HTTPException(status_code=401, detail="Session expired or invalid")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def create_session_cookie(user_id: int) -> str:
    s = get_serializer()
    return s.dumps({"user_id": user_id})
