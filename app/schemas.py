from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

Difficulty = Literal["easy", "medium", "hard"]
Status = Literal["solved", "revisit", "stuck"]


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProblemIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    topic: str = Field(min_length=1, max_length=50)
    difficulty: Difficulty
    status: Status
    notes: str = Field(default="", max_length=2000)


class ProblemOut(ProblemIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    review_on: date | None
    created_at: datetime


class TopicStat(BaseModel):
    topic: str
    total: int
    unsolved: int
