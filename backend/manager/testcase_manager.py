from elasticsearch import NotFoundError

from search.connection import TESTCASE_INDEX, es


async def save_testcases(challenge_id: str, testcases: str) -> None:
    await es.index(
        index=TESTCASE_INDEX,
        id=challenge_id,
        document={"challenge_id": challenge_id, "testcases": testcases},
    )


async def get_testcases_by_challenge(challenge_id: str) -> str | None:
    """Returns the stored test cases (a JSON string) for a challenge, or None."""
    try:
        res = await es.get(index=TESTCASE_INDEX, id=challenge_id)
        return res["_source"].get("testcases")
    except NotFoundError:
        return None
