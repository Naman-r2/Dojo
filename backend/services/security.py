import os
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from schemas.schemas import TokenData

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is not set. Add it to backend/.env (see .env.example).")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
REFRESH_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Used by Swagger UI's "Authorize" button
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def create_token(data: dict, expires_delta: timedelta) -> str:
    to_encode = {**data, "exp": datetime.now(timezone.utc) + expires_delta}
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def create_access_token(user_id: str, email: str) -> str:
    return create_token(
        {"sub": user_id, "user_id": user_id, "email": email, "type": "access"},
        timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(user_id: str, email: str) -> str:
    return create_token(
        {"sub": user_id, "user_id": user_id, "email": email, "type": "refresh"},
        timedelta(minutes=REFRESH_TOKEN_EXPIRE_MINUTES),
    )


def decode_token(token: str) -> TokenData | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
    if payload.get("type") == "refresh":
        return None  # refresh tokens cannot be used as access tokens
    return TokenData(user_id=payload.get("user_id"), email=payload.get("email"))


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """Validates the bearer token and returns the full user document."""
    # Imported here to avoid a circular import with manager.auth_manager.
    from manager.auth_manager import get_user_by_id

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token_data = decode_token(token)
    if not token_data or not token_data.user_id:
        raise credentials_exception

    user = await get_user_by_id(token_data.user_id)
    if not user:
        raise credentials_exception
    return user
