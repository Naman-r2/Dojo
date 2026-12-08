from collections import defaultdict
from typing import List

from schemas.schemas import GroupLeaderboardEntry, LeaderboardEntry
from utils.es_utils import get_leaderboard


async def get_global_leaderboard_es() -> List[LeaderboardEntry]:
    """Sums each user's XP across all of their groups."""
    totals: dict[str, dict] = defaultdict(lambda: {"xp": 0.0, "username": "Unknown"})
    for entry in await get_leaderboard():
        user_id = entry.get("user_id")
        if not user_id:
            continue
        totals[user_id]["xp"] += entry.get("xp") or 0.0
        if entry.get("username"):
            totals[user_id]["username"] = entry["username"]

    board = [LeaderboardEntry(user_id=uid, username=d["username"], xp=d["xp"]) for uid, d in totals.items()]
    return sorted(board, key=lambda e: e.xp, reverse=True)


async def get_group_leaderboard_es(group_id: str) -> List[GroupLeaderboardEntry]:
    board = [
        GroupLeaderboardEntry(
            user_id=entry["user_id"],
            username=entry.get("username") or "Unknown",
            xp=entry.get("xp") or 0.0,
            group_id=group_id,
        )
        for entry in await get_leaderboard(group_id=group_id)
        if entry.get("user_id")
    ]
    return sorted(board, key=lambda e: e.xp, reverse=True)
