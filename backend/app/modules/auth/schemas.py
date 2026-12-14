from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

UserRole = Literal["ADMIN", "TEACHER"]


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class UserCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=150)
    email: EmailStr
    password: str = Field(min_length=1)
    role: UserRole
    specialty: str | None = Field(default=None, max_length=100)


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    specialty: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None

    @field_validator("full_name")
    @classmethod
    def reject_null_full_name(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("O nome completo não pode ser nulo.")
        return value

    @field_validator("is_active")
    @classmethod
    def reject_null_is_active(cls, value: bool | None) -> bool:
        if value is None:
            raise ValueError("O estado ativo não pode ser nulo.")
        return value


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: UserRole
    specialty: str | None
    is_active: bool
    created_at: datetime
