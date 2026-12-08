import asyncio
from datetime import datetime, timedelta, timezone
from typing import List
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from manager.auth_manager import get_user_by_id
from manager.group_manager_es import get_group_es
from manager.testcase_manager import save_testcases
from schemas.schemas import ChallengeCreate, ChallengeOut, FeedbackOut
from search.connection import CHALLENGE_INDEX, SUBMISSION_INDEX, es
from services.agents.challenge_graph import generate_challenge
from services.agents.llm import AgentConfigError
from services.github_service import create_challenge_repository_and_invite
from services.notifications import notify_challenge_started
from services.security import get_current_user
from services.sns_notify import notify_member_of_new_repo
from utils.es_utils import get_challenge_by_id, save_challenge

CHALLENGE_DURATION = timedelta(hours=8)

router = APIRouter(prefix="/challenges", tags=["Challenges"])


async def setup_challenge_repos_for_group(challenge: dict, member_ids: List[str]):
    """Background task: one private GitHub repo per member, then an in-app notification and an SNS e-mail."""
    deadline = datetime.fromisoformat(challenge["deadline"]).strftime("%Y-%m-%d %H:%M UTC")

    for user_id in member_ids:
        try:
            user = await get_user_by_id(user_id)
            if not user:
                continue

            repo = None
            if user.get("github_username"):
                repo = await asyncio.to_thread(
                    create_challenge_repository_and_invite,
                    challenge_id=challenge["id"],
                    user_id=user_id,
                    collaborator_username=user["github_username"],
                )

            await notify_challenge_started(
                user_id=user_id,
                challenge_id=challenge["id"],
                challenge_title=challenge["Topic"],
                deadline=deadline,
                repo_name=repo["repo_name"] if repo else None,
                clone_url=repo["clone_url"] if repo else None,
            )
            if user.get("email"):
                await asyncio.to_thread(
                    notify_member_of_new_repo,
                    email=user["email"],
                    challenge_title=challenge["Topic"],
                    repo_name=repo["repo_name"] if repo else None,
                    clone_url=repo["clone_url"] if repo else None,
                    api_description=challenge.get("breakdown"),
                    deadline=deadline,
                )
        except Exception as e:  # one member failing must not stop the others
            print(f"[challenge {challenge['id']}] Setup failed for user {user_id}: {e}")
        await asyncio.sleep(1)  # stay well inside GitHub's secondary rate limits


@router.post("/", response_model=ChallengeOut, status_code=201)
async def create_challenge(
    challenge: ChallengeCreate,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
):
    """Generates a challenge with the LangGraph pipeline, then sets up repos in the background."""
    group = await get_group_es(challenge.group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    members = group.get("members") or []
    if current_user["id"] not in members:
        raise HTTPException(status_code=403, detail="Join the group before creating a challenge in it")

    try:
        generated = await generate_challenge(topic=challenge.Topic, difficulty=challenge.difficulty)
    except AgentConfigError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        print(f"[challenge] Generation failed: {e!r}")
        raise HTTPException(status_code=502, detail=f"Challenge generation failed: {e}")

    now = datetime.now(timezone.utc)
    doc = {
        **challenge.model_dump(),
        "id": str(uuid4()),
        "created_by": current_user["id"],
        "created_at": now.isoformat(),
        "deadline": (now + CHALLENGE_DURATION).isoformat(),
        "problem_statement": generated["problem_statement"],
        "breakdown": generated.get("breakdown", ""),
    }
    await save_testcases(doc["id"], generated["testcases"])
    await save_challenge(doc)

    background_tasks.add_task(setup_challenge_repos_for_group, doc, members)
    return doc


@router.get("/group/{group_id}/previous", response_model=List[ChallengeOut])
async def get_previous_challenges(group_id: str, current_user=Depends(get_current_user)):
    """All challenges of a group, newest first."""
    results = await es.search(
        index=CHALLENGE_INDEX,
        query={"term": {"group_id": group_id}},
        sort=[{"created_at": {"order": "desc", "unmapped_type": "date", "missing": "_last"}}],
        size=100,
    )
    return [hit["_source"] for hit in results["hits"]["hits"]]


@router.get("/feedback/{user_id}", response_model=List[FeedbackOut])
async def get_recent_feedback(user_id: str, current_user=Depends(get_current_user)):
    """The user's two most recent evaluated submissions."""
    results = await es.search(
        index=SUBMISSION_INDEX,
        query={"bool": {"filter": [{"term": {"user_id": user_id}}, {"term": {"status": "completed"}}]}},
        sort=[{"processed_at": {"order": "desc", "unmapped_type": "date"}}],
        size=2,
    )
    return [hit["_source"] for hit in results["hits"]["hits"]]


@router.get("/{challenge_id}", response_model=ChallengeOut)
async def get_challenge(challenge_id: str, current_user=Depends(get_current_user)):
    challenge = await get_challenge_by_id(challenge_id)
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")
    return challenge
