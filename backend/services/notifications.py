"""In-app notifications.

Replaces the old AWS SNS e-mails: instead of publishing to a topic, each
notification is stored per user in Elasticsearch and shown in the UI
(GET /notifications). No external account is needed.
"""
from datetime import datetime, timezone
from uuid import uuid4

from search.connection import NOTIFICATION_INDEX, es


async def notify_user(
    user_id: str,
    title: str,
    message: str,
    challenge_id: str | None = None,
    repo_name: str | None = None,
    clone_url: str | None = None,
) -> dict:
    doc = {
        "id": str(uuid4()),
        "user_id": user_id,
        "challenge_id": challenge_id,
        "title": title,
        "message": message,
        "repo_name": repo_name,
        "clone_url": clone_url,
        "read": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await es.index(index=NOTIFICATION_INDEX, id=doc["id"], document=doc, refresh="wait_for")
    return doc


async def notify_challenge_started(
    user_id: str,
    challenge_id: str,
    challenge_title: str,
    deadline: str,
    repo_name: str | None,
    clone_url: str | None,
) -> dict:
    if clone_url:
        message = (
            f"Your private repository {repo_name} is ready. Accept the collaborator invitation "
            f"GitHub sent you, clone it, and push your solution before {deadline}. "
            "Every push is evaluated automatically."
        )
    else:
        message = (
            "The challenge is live, but your GitHub repository could not be created. "
            "Repositories are created when a challenge starts, so check that your GitHub "
            "username is set on your profile before the next one."
        )
    return await notify_user(
        user_id=user_id,
        title=f"New challenge: {challenge_title}",
        message=message,
        challenge_id=challenge_id,
        repo_name=repo_name,
        clone_url=clone_url,
    )


async def list_notifications(user_id: str, limit: int = 50) -> list[dict]:
    res = await es.search(
        index=NOTIFICATION_INDEX,
        query={"term": {"user_id": user_id}},
        sort=[{"created_at": {"order": "desc", "unmapped_type": "date"}}],
        size=limit,
    )
    return [hit["_source"] for hit in res["hits"]["hits"]]


async def mark_all_read(user_id: str) -> int:
    res = await es.update_by_query(
        index=NOTIFICATION_INDEX,
        query={"bool": {"filter": [{"term": {"user_id": user_id}}, {"term": {"read": False}}]}},
        script={"source": "ctx._source.read = true", "lang": "painless"},
        refresh=True,
        conflicts="proceed",
    )
    return res.get("updated", 0)
