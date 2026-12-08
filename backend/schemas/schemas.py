from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


# ---------------- Users & auth ----------------
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=4, max_length=72)

    @field_validator("password")
    @classmethod
    def _fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password is too long (72 bytes maximum)")
        return value


class UserUpdate(BaseModel):
    github_username: str = Field(min_length=1, max_length=39, pattern=r"^[A-Za-z0-9-]+$")


class UserOut(BaseModel):
    id: str
    username: str
    email: EmailStr
    github_username: Optional[str] = None


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[str] = None
    email: Optional[EmailStr] = None


# ---------------- Groups ----------------
class GroupCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=2, max_length=500)


class GroupOut(BaseModel):
    # Not derived from GroupCreate: its length limits apply to new input only,
    # and groups stored before those limits existed must still be readable.
    id: str
    name: str
    description: str = ""
    created_by: Optional[str] = None
    members: List[str] = []


class GroupMember(BaseModel):
    id: str
    username: str
    github_username: Optional[str] = None


# ---------------- Challenges ----------------
class ChallengeCreate(BaseModel):
    Topic: str = Field(min_length=3, max_length=200)
    difficulty: Literal["Easy", "Medium", "Hard"]
    group_id: str


class ChallengeOut(BaseModel):
    id: str
    Topic: str
    difficulty: str
    group_id: str
    created_by: Optional[str] = None
    problem_statement: Optional[str] = None
    breakdown: Optional[str] = None
    created_at: Optional[datetime] = None
    deadline: Optional[datetime] = None

    @model_validator(mode="before")
    @classmethod
    def _legacy_topic(cls, data):
        # Some challenges stored before the rewrite use a lowercase "topic" key.
        if isinstance(data, dict) and "Topic" not in data and data.get("topic"):
            data = {**data, "Topic": data["topic"]}
        return data


# ---------------- Submissions ----------------
class SubmissionOut(BaseModel):
    id: str
    challenge_id: str
    user_id: str
    username: Optional[str] = None
    repo_name: str
    clone_url: str
    commit_hash: str
    commit_message: Optional[str] = None
    status: str
    score: Optional[float] = None
    feedback: Optional[str] = None
    created_at: Optional[datetime] = None
    processed_at: Optional[datetime] = None


class FeedbackOut(BaseModel):
    challenge_id: str
    score: Optional[float] = None
    feedback: Optional[str] = None
    processed_at: Optional[datetime] = None


# ---------------- Leaderboard ----------------
class LeaderboardEntry(BaseModel):
    user_id: str
    username: str
    xp: float


class GroupLeaderboardEntry(LeaderboardEntry):
    group_id: str


# ---------------- Notifications ----------------
class NotificationOut(BaseModel):
    id: str
    title: str
    message: str
    challenge_id: Optional[str] = None
    repo_name: Optional[str] = None
    clone_url: Optional[str] = None
    read: bool = False
    created_at: datetime
