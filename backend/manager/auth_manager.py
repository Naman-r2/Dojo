from datetime import datetime, timezone
from uuid import uuid4

from elasticsearch import NotFoundError

from schemas.schemas import UserCreate, UserUpdate
from search.connection import USER_INDEX, es
from utils.password_utils import hash_password


async def create_user(user: UserCreate) -> dict:
    user_id = str(uuid4())
    doc = {
        "id": user_id,
        "username": user.username,
        "email": user.email.lower(),
        "hashed_password": hash_password(user.password),
        "github_username": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    # wait_for: the user must be searchable by e-mail as soon as register returns.
    await es.index(index=USER_INDEX, id=user_id, document=doc, refresh="wait_for")
    return doc


async def get_user_by_email(email: str) -> dict | None:
    # New accounts are stored lower-cased; the exact form is also tried so that
    # accounts created before that keep working.
    candidates = list({email.strip().lower(), email.strip()})
    response = await es.search(index=USER_INDEX, query={"terms": {"email": candidates}}, size=1)
    hits = response["hits"]["hits"]
    return hits[0]["_source"] if hits else None


async def get_user_by_id(user_id: str) -> dict | None:
    try:
        response = await es.get(index=USER_INDEX, id=user_id)
        return response["_source"]
    except NotFoundError:
        return None


async def get_users_by_ids(user_ids: list[str]) -> list[dict]:
    if not user_ids:
        return []
    response = await es.mget(index=USER_INDEX, ids=user_ids)
    return [doc["_source"] for doc in response["docs"] if doc.get("found")]


async def update_user_profile(user_id: str, user_update: UserUpdate) -> dict | None:
    try:
        await es.update(
            index=USER_INDEX,
            id=user_id,
            doc={"github_username": user_update.github_username},
            refresh="wait_for",
        )
        return await get_user_by_id(user_id)
    except NotFoundError:
        return None


async def delete_user_by_id(user_id: str) -> bool:
    try:
        await es.delete(index=USER_INDEX, id=user_id, refresh="wait_for")
        return True
    except NotFoundError:
        return False
