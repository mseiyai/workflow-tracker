from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator


TaskStatus = Literal["pending", "in_progress", "done"]


class CreateTaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[
        str,
        StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=120),
    ]

    @field_validator("title")
    @classmethod
    def reject_nul(cls, title: str) -> str:
        if "\x00" in title:
            raise ValueError("Title must not contain a NUL character")
        return title


class UpdateTaskStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: TaskStatus


class TaskResponse(BaseModel):
    id: int
    title: str
    status: TaskStatus


class SummaryResponse(BaseModel):
    total: int
    pending: int
    in_progress: int
    done: int
    open: int


class VersionResponse(BaseModel):
    version: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"]


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    is_active: bool
