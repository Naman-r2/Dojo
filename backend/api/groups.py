from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from manager.auth_manager import get_users_by_ids
from manager.group_manager_es import (
    create_group_es,
    delete_group_es,
    get_group_es,
    get_group_members_es,
    join_group_es,
    list_groups_es,
)
from schemas.schemas import GroupCreate, GroupMember, GroupOut
from services.security import get_current_user

router = APIRouter(prefix="/groups", tags=["Groups"])


@router.post("/", response_model=GroupOut)
async def create_group(group: GroupCreate, current_user=Depends(get_current_user)):
    return await create_group_es(group, current_user["id"])


@router.get("/", response_model=List[GroupOut])
async def list_groups(current_user=Depends(get_current_user)):
    return await list_groups_es()


@router.get("/{group_id}", response_model=GroupOut)
async def get_group(group_id: str, current_user=Depends(get_current_user)):
    group = await get_group_es(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


@router.post("/{group_id}/join", response_model=GroupOut)
async def join_group(group_id: str, current_user=Depends(get_current_user)):
    return await join_group_es(group_id, current_user["id"])


@router.get("/{group_id}/members", response_model=List[GroupMember])
async def get_group_members(group_id: str, current_user=Depends(get_current_user)):
    return await get_users_by_ids(await get_group_members_es(group_id))


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(group_id: str, current_user=Depends(get_current_user)):
    group = await get_group_es(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    if group.get("created_by") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only the group's creator can delete it")
    await delete_group_es(group_id)
