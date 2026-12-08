import asyncio
import hashlib
import hmac
import json
import os
import re
import traceback
from datetime import datetime, timezone
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request

from manager.auth_manager import get_user_by_id
from manager.testcase_manager import get_testcases_by_challenge
from search.connection import SUBMISSION_INDEX, es
from services.agents.evaluation_graph import evaluate_submission
from utils.es_utils import get_best_score, update_leaderboard_xp
from utils.git_utils import get_code_from_repo

load_dotenv()

router = APIRouter(prefix="/webhook", tags=["GitHub Webhook"])

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
MAX_EVALUATIONS_PER_CHALLENGE = 3
# Repos are named dojo-<challenge uuid>-<user uuid> (see services/github_service.py)
REPO_NAME_PATTERN = re.compile(r"(?:^|/)dojo-([a-f0-9-]{36})-([a-f0-9-]{36})$")


def verify_signature(payload_body: bytes, signature: str | None) -> bool:
    if not WEBHOOK_SECRET or not signature or not signature.startswith("sha256="):
        return False
    expected = hmac.new(WEBHOOK_SECRET.encode(), msg=payload_body, digestmod=hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.removeprefix("sha256="))


async def process_submission(submission: dict):
    """Background task: clone the pushed commit, grade it, record score, feedback and XP."""
    submission_id = submission["id"]
    result = {"status": "error", "score": 0.0, "feedback": ""}

    try:
        testcases = await get_testcases_by_challenge(submission["challenge_id"])
        if not testcases:
            raise ValueError("This challenge has no test cases to evaluate against.")

        code = await asyncio.to_thread(
            get_code_from_repo, clone_url=submission["clone_url"], commit_hash=submission["commit_hash"]
        )
        evaluation = await evaluate_submission(user_code=code, test_cases=testcases)
        score = float(evaluation["score"])

        # XP is the improvement over the user's previous best, so re-pushing the
        # same solution cannot farm points.
        previous_best = await get_best_score(submission["user_id"], submission["challenge_id"])
        result = {"status": "completed", "score": score, "feedback": evaluation["feedback"]}
        if score > previous_best:
            await update_leaderboard_xp(
                user_id=submission["user_id"],
                challenge_id=submission["challenge_id"],
                xp_to_add=round(score - previous_best),
                username=submission.get("username"),
            )
        print(f"[submission {submission_id}] Evaluated: {score}/100")
    except Exception as e:
        print(f"[submission {submission_id}] Evaluation failed: {e}\n{traceback.format_exc()}")
        result["feedback"] = f"Evaluation could not be completed: {e}"

    await es.update(
        index=SUBMISSION_INDEX,
        id=submission_id,
        doc={**result, "processed_at": datetime.now(timezone.utc).isoformat()},
        refresh="wait_for",
    )


# GitHub posts to WEBHOOK_URL + "/webhook". The second path keeps hooks that were
# registered by older versions of this backend (which served /webhook/webhook) working.
@router.post("")
@router.post("/webhook", include_in_schema=False)
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str = Header(None),
    x_github_event: str = Header(None),
):
    body = await request.body()
    if not verify_signature(body, x_hub_signature_256):
        raise HTTPException(status_code=403, detail="Invalid signature")

    if x_github_event == "ping":
        return {"status": "ok"}
    if x_github_event != "push":
        return {"status": "ignored", "reason": f"Event '{x_github_event}' is not a push."}

    payload = json.loads(body)
    if payload.get("deleted"):
        return {"status": "ignored", "reason": "Branch deletion."}

    head_commit = payload.get("head_commit") or {}
    changed_files = [f.lower() for f in head_commit.get("modified", []) + head_commit.get("added", [])]
    if changed_files and all(f == "readme.md" for f in changed_files):
        return {"status": "ignored", "reason": "README-only change."}

    repository = payload.get("repository") or {}
    repo_name = repository.get("full_name", "")
    match = REPO_NAME_PATTERN.search(repo_name)
    if not match:
        return {"status": "ignored", "reason": f"'{repo_name}' is not a DevDojo challenge repo."}
    challenge_id, user_id = match.groups()

    user = await get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="The repo's user no longer exists in DevDojo.")

    evaluated = await es.count(
        index=SUBMISSION_INDEX,
        query={
            "bool": {
                "filter": [
                    {"term": {"challenge_id": challenge_id}},
                    {"term": {"user_id": user_id}},
                    {"terms": {"status": ["completed", "pending"]}},
                ]
            }
        },
    )
    if evaluated["count"] >= MAX_EVALUATIONS_PER_CHALLENGE:
        return {"status": "ignored", "reason": "Evaluation limit for this challenge reached."}

    submission = {
        "id": str(uuid4()),
        "challenge_id": challenge_id,
        "user_id": user_id,
        "username": user.get("username", user_id),
        "repo_name": repo_name,
        "clone_url": repository["clone_url"],
        "commit_hash": payload["after"],
        "commit_message": head_commit.get("message", ""),
        "source": "webhook",
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await es.index(index=SUBMISSION_INDEX, id=submission["id"], document=submission, refresh="wait_for")
    background_tasks.add_task(process_submission, submission)
    return {"status": "submitted", "submission_id": submission["id"]}
