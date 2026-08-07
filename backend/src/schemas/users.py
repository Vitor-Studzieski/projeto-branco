"""Contratos da administração de usuários da loja."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserRole(str, Enum):
    KITCHEN = "kitchen"
    MANAGER = "manager"
    RECEIVING = "receiving"


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    store_id: UUID
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=8, max_length=72)
    role: UserRole

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("O nome precisa ter pelo menos dois caracteres.")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if "@" not in value or value.startswith("@") or value.endswith("@"):
            raise ValueError("Informe um e-mail válido.")
        return value


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    active: Optional[bool] = None
    role: Optional[UserRole] = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        if len(value) < 2:
            raise ValueError("O nome precisa ter pelo menos dois caracteres.")
        return value


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    store_id: UUID
    email: str
    name: str
    active: bool
    must_change_profile: bool
    role: UserRole
    created_at: datetime
    updated_at: datetime


class UserAlreadyExistsError(ValueError):
    """E-mail ou vínculo já existe no Supabase."""


class UserNotFoundError(LookupError):
    """Usuário não foi encontrado na loja informada."""


class UserAuthorizationError(PermissionError):
    """Usuário autenticado não pode administrar a equipe."""


class UserStateError(ValueError):
    """Alteração deixaria a loja sem um gerente ativo."""
