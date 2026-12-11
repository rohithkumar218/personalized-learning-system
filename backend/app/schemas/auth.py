from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator, model_validator


Password = Annotated[str, StringConstraints(min_length=10, max_length=128)]


def validate_password_strength(password: str) -> str:
    if not any(char.islower() for char in password):
        raise ValueError("Password must contain a lowercase letter.")
    if not any(char.isupper() for char in password):
        raise ValueError("Password must contain an uppercase letter.")
    if not any(char.isdigit() for char in password):
        raise ValueError("Password must contain a number.")
    return password


class UserProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    educational_qualification: str
    learning_interests: list[str]
    learning_goals: str
    profile_image: str | None
    updated_at: datetime


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime
    profile: UserProfileRead


class RegisterRequest(BaseModel):
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
    email: EmailStr
    password: Password
    confirm_password: Annotated[str, StringConstraints(min_length=10, max_length=128)]
    educational_qualification: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)
    ]
    learning_interests: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]] = Field(
        min_length=1,
        max_length=20,
    )
    learning_goals: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=1000)]

    @field_validator("password")
    @classmethod
    def password_strength(cls, value: str) -> str:
        return validate_password_strength(value)

    @model_validator(mode="after")
    def passwords_match(self) -> "RegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class LoginRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    remember_me: bool = False
    expected_role: Annotated[str, StringConstraints(strip_whitespace=True)] | None = None


class GoogleAuthRequest(BaseModel):
    credential: Annotated[str, StringConstraints(min_length=10, max_length=8000)]
    remember_me: bool = False
    expected_role: Annotated[str, StringConstraints(strip_whitespace=True)] | None = None


class ProfileUpdateRequest(BaseModel):
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)] | None = None
    educational_qualification: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)
    ] | None = None
    learning_interests: list[
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    ] | None = Field(default=None, max_length=20)
    learning_goals: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=5, max_length=1000)
    ] | None = None
    profile_image: Annotated[str, StringConstraints(max_length=500)] | None = None


class PasswordChangeRequest(BaseModel):
    current_password: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    new_password: Password

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, value: str) -> str:
        return validate_password_strength(value)


class CsrfResponse(BaseModel):
    csrf_token: str
