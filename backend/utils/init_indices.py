"""Creates the Elasticsearch indices with explicit mappings.

Runs automatically on app startup; can also be run by hand:
    python -m utils.init_indices
"""
import asyncio

from search.connection import (
    CHALLENGE_INDEX,
    GROUP_INDEX,
    LEADERBOARD_INDEX,
    NOTIFICATION_INDEX,
    SUBMISSION_INDEX,
    TESTCASE_INDEX,
    USER_INDEX,
    es,
)

MAPPINGS: dict[str, dict] = {
    USER_INDEX: {
        "id": {"type": "keyword"},
        "username": {"type": "keyword"},
        "email": {"type": "keyword"},
        "hashed_password": {"type": "keyword", "index": False},
        "github_username": {"type": "keyword"},
        "created_at": {"type": "date"},
    },
    GROUP_INDEX: {
        "id": {"type": "keyword"},
        "name": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
        "description": {"type": "text"},
        "created_by": {"type": "keyword"},
        "created_at": {"type": "date"},
        "members": {"type": "keyword"},
    },
    CHALLENGE_INDEX: {
        "id": {"type": "keyword"},
        "Topic": {"type": "text"},
        "difficulty": {"type": "keyword"},
        "group_id": {"type": "keyword"},
        "created_by": {"type": "keyword"},
        "created_at": {"type": "date"},
        "deadline": {"type": "date"},
        "problem_statement": {"type": "text"},
        "breakdown": {"type": "text", "index": False},
    },
    TESTCASE_INDEX: {
        "challenge_id": {"type": "keyword"},
        "testcases": {"type": "text", "index": False},
    },
    SUBMISSION_INDEX: {
        "id": {"type": "keyword"},
        "challenge_id": {"type": "keyword"},
        "user_id": {"type": "keyword"},
        "username": {"type": "keyword"},
        "repo_name": {"type": "keyword"},
        "clone_url": {"type": "keyword", "index": False},
        "commit_hash": {"type": "keyword"},
        "commit_message": {"type": "text", "index": False},
        "source": {"type": "keyword"},
        "status": {"type": "keyword"},
        "score": {"type": "float"},
        "feedback": {"type": "text", "index": False},
        "created_at": {"type": "date"},
        "processed_at": {"type": "date"},
    },
    LEADERBOARD_INDEX: {
        "user_id": {"type": "keyword"},
        "username": {"type": "keyword"},
        "group_id": {"type": "keyword"},
        "xp": {"type": "float"},
    },
    NOTIFICATION_INDEX: {
        "id": {"type": "keyword"},
        "user_id": {"type": "keyword"},
        "challenge_id": {"type": "keyword"},
        "title": {"type": "text"},
        "message": {"type": "text", "index": False},
        "repo_name": {"type": "keyword"},
        "clone_url": {"type": "keyword", "index": False},
        "read": {"type": "boolean"},
        "created_at": {"type": "date"},
    },
}


async def ensure_indices() -> None:
    for index_name, properties in MAPPINGS.items():
        if await es.indices.exists(index=index_name):
            continue
        await es.indices.create(index=index_name, mappings={"properties": properties})
        print(f"[ES] Created index: {index_name}")


if __name__ == "__main__":
    async def _main():
        await ensure_indices()
        await es.close()

    asyncio.run(_main())
