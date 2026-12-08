from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from manager.auth_manager import create_user, delete_user_by_id, get_user_by_email, update_user_profile
from schemas.schemas import Token, UserCreate, UserOut, UserUpdate
from services.sns_notify import subscribe_user_to_topic
from services.security import create_access_token, create_refresh_token, get_current_user
from utils.password_utils import verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate, background_tasks: BackgroundTasks):
    if await get_user_by_email(user.email):
        raise HTTPException(status_code=400, detail="User with this email already exists")
    new_user = await create_user(user)
    # E-mail subscription (AWS sends a confirmation mail); a no-op when SNS is not configured.
    background_tasks.add_task(subscribe_user_to_topic, user.email)
    return new_user


@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = await get_user_by_email(form_data.username)
    if not user or not verify_password(form_data.password, user.get("hashed_password", "")):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return Token(
        access_token=create_access_token(user_id=user["id"], email=user["email"]),
        refresh_token=create_refresh_token(user_id=user["id"], email=user["email"]),
    )


@router.get("/me", response_model=UserOut)
async def get_me(current_user: dict = Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=UserOut)
async def update_me(user_update: UserUpdate, current_user: dict = Depends(get_current_user)):
    updated_user = await update_user_profile(current_user["id"], user_update)
    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found")
    return updated_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(current_user: dict = Depends(get_current_user)):
    if not await delete_user_by_id(current_user["id"]):
        raise HTTPException(status_code=404, detail="User not found or already deleted")
