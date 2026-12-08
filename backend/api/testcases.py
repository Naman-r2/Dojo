import json

from fastapi import APIRouter, Depends, HTTPException

from manager.testcase_manager import get_testcases_by_challenge
from services.security import get_current_user

router = APIRouter(prefix="/testcases", tags=["TestCases"])


@router.get("/{challenge_id}", response_model=dict)
async def get_testcases(challenge_id: str, user=Depends(get_current_user)):
    """Test cases of a challenge: a list of cases, or raw text for older challenges."""
    testcases = await get_testcases_by_challenge(challenge_id)
    if not testcases:
        raise HTTPException(status_code=404, detail="Test cases not found for this challenge.")
    try:
        return {"challenge_id": challenge_id, "testcases": json.loads(testcases)}
    except (json.JSONDecodeError, TypeError):
        return {"challenge_id": challenge_id, "testcases": testcases}
