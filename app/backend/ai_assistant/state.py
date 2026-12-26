from typing import TypedDict
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated
from models import User


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=400)]
    donation_id: int | None = Field(None, ge=1, le=2147483647)


class State(TypedDict, total=False):
    user: User
    query: Question
    intent: str
    summary: str
    rows: list[str]
    answer: str
    assisted: bool
