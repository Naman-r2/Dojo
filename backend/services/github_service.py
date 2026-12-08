import os
from typing import Dict, Optional

from dotenv import load_dotenv
from github import Auth, Github, GithubException

load_dotenv()

GITHUB_ACCESS_TOKEN = os.getenv("GITHUB_ACCESS_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")

g = Github(auth=Auth.Token(GITHUB_ACCESS_TOKEN)) if GITHUB_ACCESS_TOKEN else None


def webhook_endpoint() -> str:
    """Public URL GitHub should POST push events to (the backend's /webhook route)."""
    base = WEBHOOK_URL.rstrip("/")
    return base if base.endswith("/webhook") else base + "/webhook"


def is_configured() -> bool:
    return bool(g and WEBHOOK_URL and WEBHOOK_SECRET)


def create_challenge_repository_and_invite(
    challenge_id: str,
    user_id: str,
    collaborator_username: str,
) -> Optional[Dict[str, str]]:
    """
    Creates the private repo `dojo-<challenge_id>-<user_id>`, invites the user
    as collaborator and registers the push webhook. Returns None on failure.

    Blocking (GitHub API); call it with asyncio.to_thread from async code.
    """
    if not is_configured():
        print("[github] GITHUB_ACCESS_TOKEN, WEBHOOK_URL and WEBHOOK_SECRET must all be set; skipping repo creation.")
        return None

    repo_name = f"dojo-{challenge_id}-{user_id}"
    hook_config = {"url": webhook_endpoint(), "content_type": "json", "secret": WEBHOOK_SECRET}

    try:
        owner = g.get_user()
        try:
            repo = owner.create_repo(
                name=repo_name,
                private=True,
                auto_init=True,
                description=f"DevDojo submission repo for challenge {challenge_id}",
            )
        except GithubException as e:
            if e.status != 422:
                raise
            repo = g.get_repo(f"{owner.login}/{repo_name}")  # already exists: reuse it

        # The account that owns the repos already has push access, and GitHub
        # rejects an owner inviting themselves.
        if collaborator_username.lower() != owner.login.lower():
            repo.add_to_collaborators(collaborator_username, permission="push")
        if not any(hook.config.get("url") == hook_config["url"] for hook in repo.get_hooks()):
            repo.create_hook("web", config=hook_config, events=["push"], active=True)

        return {"repo_name": repo.full_name, "clone_url": repo.clone_url}
    except GithubException as e:
        print(f"[github] Could not set up {repo_name}: {e.status} {e.data}")
        return None
    except Exception as e:  # network errors: the member still gets a "no repo" notification
        print(f"[github] Could not set up {repo_name}: {e}")
        return None
