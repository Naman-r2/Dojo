from typing import Dict, Optional

from elasticsearch import NotFoundError

from search.connection import CHALLENGE_INDEX, LEADERBOARD_INDEX, SUBMISSION_INDEX, es


# ---------------- Challenges ----------------
async def save_challenge(challenge: Dict) -> str:
    res = await es.index(index=CHALLENGE_INDEX, id=challenge["id"], document=challenge, refresh="wait_for")
    return res["_id"]


async def get_challenge_by_id(challenge_id: str) -> Dict | None:
    try:
        res = await es.get(index=CHALLENGE_INDEX, id=challenge_id)
        return res["_source"]
    except NotFoundError:
        return None


# ---------------- Submissions ----------------
async def get_submission_by_id(submission_id: str) -> Dict | None:
    try:
        res = await es.get(index=SUBMISSION_INDEX, id=submission_id)
        return res["_source"]
    except NotFoundError:
        return None


async def get_best_score(user_id: str, challenge_id: str) -> float:
    """Highest score among the user's already-evaluated submissions for a challenge."""
    res = await es.search(
        index=SUBMISSION_INDEX,
        query={
            "bool": {
                "filter": [
                    {"term": {"challenge_id": challenge_id}},
                    {"term": {"user_id": user_id}},
                    {"term": {"status": "completed"}},
                ]
            }
        },
        aggs={"best": {"max": {"field": "score"}}},
        size=0,
    )
    return res["aggregations"]["best"]["value"] or 0.0


# ---------------- Leaderboard ----------------
async def update_leaderboard_xp(user_id: str, challenge_id: str, xp_to_add: float, username: Optional[str] = None):
    """Adds XP to a user's entry on the leaderboard of the challenge's group (upsert)."""
    challenge = await get_challenge_by_id(challenge_id)
    if not challenge:
        print(f"[leaderboard] Challenge {challenge_id} not found; XP not recorded.")
        return
    group_id = challenge.get("group_id")
    if not group_id:
        print(f"[leaderboard] Challenge {challenge_id} has no group; XP not recorded.")
        return

    username = username or user_id
    await es.update(
        index=LEADERBOARD_INDEX,
        id=f"{group_id}_{user_id}",
        script={
            "source": (
                "ctx._source.xp = (ctx._source.xp == null ? 0 : ctx._source.xp) + params.xp; "
                "ctx._source.username = params.username"
            ),
            "lang": "painless",
            "params": {"xp": xp_to_add, "username": username},
        },
        upsert={"user_id": user_id, "group_id": group_id, "username": username, "xp": xp_to_add},
        refresh="wait_for",
        retry_on_conflict=3,
    )


async def get_leaderboard(group_id: str | None = None) -> list[Dict]:
    query = {"term": {"group_id": group_id}} if group_id else {"match_all": {}}
    results = await es.search(index=LEADERBOARD_INDEX, query=query, size=1000)
    return [hit["_source"] for hit in results["hits"]["hits"]]
