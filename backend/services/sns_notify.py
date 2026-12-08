"""E-mail notifications through AWS SNS.

Optional: when AWS_REGION / SNS_TOPIC_ARN / credentials are missing or
invalid, every function logs and returns None instead of raising, so the app
keeps working without AWS (users still get in-app notifications, see
services/notifications.py).

The functions are blocking (boto3); call them with asyncio.to_thread or as a
FastAPI background task.
"""
import json
import os
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import boto3
from botocore.config import Config
from dotenv import load_dotenv

load_dotenv()

SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN")


def is_configured() -> bool:
    return bool(SNS_TOPIC_ARN and os.getenv("AWS_REGION"))


@lru_cache(maxsize=1)
def _client():
    return boto3.client(
        "sns",
        region_name=os.getenv("AWS_REGION"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        # Fail fast when AWS is unreachable or the credentials are no longer valid.
        config=Config(connect_timeout=5, read_timeout=10, retries={"max_attempts": 2}),
    )


def is_email_subscribed(email: str) -> bool:
    if not is_configured():
        return False
    try:
        paginator = _client().get_paginator("list_subscriptions_by_topic")
        for page in paginator.paginate(TopicArn=SNS_TOPIC_ARN):
            for sub in page.get("Subscriptions", []):
                if sub["Protocol"] == "email" and sub["Endpoint"] == email:
                    return True
        return False
    except Exception as e:
        print(f"[SNS] Failed to check subscriptions: {e}")
        return False


def subscribe_user_to_topic(email: str):
    """Subscribes an e-mail address to the topic (AWS sends a confirmation mail)."""
    if not is_configured():
        print("[SNS] Not configured; skipping e-mail subscription.")
        return None
    try:
        response = _client().subscribe(
            TopicArn=SNS_TOPIC_ARN,
            Protocol="email",
            Endpoint=email,
            # Deliver only messages addressed to this member (see MessageAttributes
            # in notify_member_of_new_repo), not every message on the topic.
            Attributes={"FilterPolicy": json.dumps({"recipient": [email]})},
            ReturnSubscriptionArn=False,  # the user confirms from the e-mail
        )
        print(f"[SNS] Subscription request sent to {email}")
        return response
    except Exception as e:
        print(f"[SNS] Could not subscribe {email}: {e}")
        return None


def notify_member_of_new_repo(
    email: str,
    challenge_title: str,
    repo_name: str | None,
    clone_url: str | None,
    api_description: str | None = None,
    deadline: str | None = None,
):
    """
    Publishes the "challenge started" e-mail for one member: repo details when
    the repo was created, the 8-hour deadline, and the challenge breakdown.
    """
    if not is_configured():
        print("[SNS] Not configured; skipping challenge e-mail.")
        return None

    deadline = deadline or (datetime.now(timezone.utc) + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M UTC")

    # SNS subjects must be ASCII and at most 100 characters.
    safe_title = "".join(c for c in challenge_title if 32 <= ord(c) < 127)
    subject = f"Your Personal Challenge Environment for '{safe_title}'"[:100]

    if clone_url:
        repo_section = (
            "Your personal, private repository for this challenge has been created.\n\n"
            f"Repo Name: {repo_name}\n"
            f"Clone URL: {clone_url}\n\n"
            "Please accept the collaborator invitation you receive from GitHub to gain push access."
        )
    else:
        repo_section = (
            "There was an issue creating your personal GitHub repository for this challenge. "
            "Please contact an administrator for assistance. You can still view the challenge "
            "details on the platform."
        )

    api_section = f"\n\nWhat to build:\n{api_description}" if api_description else ""

    message = (
        "Hello!\n\n"
        f"A new challenge, '{challenge_title}', has started in your group.\n\n"
        f"{repo_section}\n\n"
        f"Deadline: You have 8 hours to submit your solution. The deadline is {deadline}."
        f"{api_section}\n\n"
        "Good luck!\n\n"
        "- The Dojo Team\n"
    )

    try:
        response = _client().publish(TopicArn=SNS_TOPIC_ARN, Subject=subject, Message=message)
        print(f"[SNS] Sent challenge notification for {email} ({repo_name}).")
        return response
    except Exception as e:
        print(f"[SNS] Could not send notification: {e}")
        return None
