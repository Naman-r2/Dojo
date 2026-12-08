from datetime import datetime, timezone
from uuid import uuid4

from elasticsearch import NotFoundError
from fastapi import HTTPException

from schemas.schemas import GroupCreate
from search.connection import GROUP_INDEX, es


async def create_group_es(group_data: GroupCreate, user_id: str) -> dict:
    """Creates a group; the creator is its first member."""
    group_id = str(uuid4())
    doc = {
        "id": group_id,
        "name": group_data.name,
        "description": group_data.description,
        "created_by": user_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "members": [user_id],
    }
    await es.index(index=GROUP_INDEX, id=group_id, document=doc, refresh="wait_for")
    return doc


async def list_groups_es() -> list[dict]:
    response = await es.search(index=GROUP_INDEX, query={"match_all": {}}, size=1000)
    return [{**hit["_source"], "id": hit["_id"]} for hit in response["hits"]["hits"]]


async def get_group_es(group_id: str) -> dict | None:
    try:
        response = await es.get(index=GROUP_INDEX, id=group_id)
        return {**response["_source"], "id": response["_id"]}
    except NotFoundError:
        return None


async def join_group_es(group_id: str, user_id: str) -> dict:
    script = {
        "source": (
            "if (ctx._source.members == null) { ctx._source.members = [] } "
            "if (!ctx._source.members.contains(params.user_id)) { ctx._source.members.add(params.user_id) } "
            "else { ctx.op = 'noop' }"
        ),
        "lang": "painless",
        "params": {"user_id": user_id},
    }
    try:
        await es.update(index=GROUP_INDEX, id=group_id, script=script, refresh="wait_for", retry_on_conflict=3)
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Group not found")
    return await get_group_es(group_id)


async def get_group_members_es(group_id: str) -> list[str]:
    group = await get_group_es(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    return group.get("members") or []


async def delete_group_es(group_id: str) -> bool:
    try:
        await es.delete(index=GROUP_INDEX, id=group_id, refresh="wait_for")
        return True
    except NotFoundError:
        return False
