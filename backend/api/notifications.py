from typing import List

from fastapi import APIRouter, Depends

from schemas.schemas import NotificationOut
from services.notifications import list_notifications, mark_all_read
from services.security import get_current_user

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/", response_model=List[NotificationOut])
async def get_my_notifications(current_user=Depends(get_current_user)):
    return await list_notifications(current_user["id"])


@router.post("/read-all")
async def read_all_notifications(current_user=Depends(get_current_user)):
    return {"updated": await mark_all_read(current_user["id"])}
