from typing import List

from fastapi import APIRouter, Depends, HTTPException

from schemas.schemas import SubmissionOut
from search.connection import SUBMISSION_INDEX, es
from services.security import get_current_user
from utils.es_utils import get_submission_by_id

router = APIRouter(prefix="/submissions", tags=["Submissions"])


@router.get("/", response_model=List[SubmissionOut])
async def get_my_submissions(user=Depends(get_current_user)):
    """The current user's submissions, newest first."""
    res = await es.search(
        index=SUBMISSION_INDEX,
        query={"term": {"user_id": user["id"]}},
        sort=[{"created_at": {"order": "desc", "unmapped_type": "date"}}],
        size=100,
    )
    return [hit["_source"] for hit in res["hits"]["hits"]]


@router.get("/{submission_id}", response_model=SubmissionOut)
async def get_submission(submission_id: str, user=Depends(get_current_user)):
    submission = await get_submission_by_id(submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    if submission.get("user_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Not your submission")
    return submission
