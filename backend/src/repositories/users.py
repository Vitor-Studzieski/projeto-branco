"""Persistência e autorização da equipe no Supabase Cloud."""

from __future__ import annotations

import logging
from typing import Protocol
from uuid import UUID

from supabase import Client

from ..schemas.users import (
    UserAlreadyExistsError,
    UserAuthorizationError,
    UserCreate,
    UserNotFoundError,
    UserRead,
    UserRole,
    UserStateError,
    UserUpdate,
)

logger = logging.getLogger(__name__)


class UserRepository(Protocol):
    def list_for_manager(self, user_id: UUID, store_id: UUID) -> list[UserRead]:
        """Lista os usuários vinculados à loja."""

    def create(self, user_id: UUID, payload: UserCreate) -> UserRead:
        """Cria Auth, perfil e papel do usuário."""

    def update(self, user_id: UUID, target_user_id: UUID, store_id: UUID, payload: UserUpdate) -> UserRead:
        """Atualiza perfil, situação e papel dentro da loja."""


class SupabaseUserRepository:
    _select = "id,email,name,active,must_change_profile,created_at,updated_at"

    def __init__(self, client: Client):
        self.client = client

    def list_for_manager(self, user_id: UUID, store_id: UUID) -> list[UserRead]:
        self._assert_manager(user_id, store_id)
        response = (
            self.client.table("user_store_roles")
            .select(
                "store_id,users!inner(id,email,name,active,must_change_profile,created_at,updated_at),"
                "roles!inner(slug)"
            )
            .eq("store_id", str(store_id))
            .order("created_at")
            .execute()
        )
        return [self._to_schema(row, store_id) for row in (response.data or [])]

    def create(self, user_id: UUID, payload: UserCreate) -> UserRead:
        self._assert_manager(user_id, payload.store_id)
        if self._email_exists(payload.email):
            raise UserAlreadyExistsError("Já existe um usuário com este e-mail.")

        auth_user_id: UUID | None = None
        try:
            auth_response = self.client.auth.admin.create_user(
                {
                    "email": payload.email,
                    "password": payload.password,
                    "email_confirm": True,
                }
            )
            auth_user = getattr(auth_response, "user", None)
            auth_user_id = self._uuid_from_auth_user(auth_user)
            if auth_user_id is None:
                raise RuntimeError("O Supabase Auth não retornou o usuário criado.")

            self.client.table("users").insert(
                {
                    "id": str(auth_user_id),
                    "email": payload.email,
                    "name": payload.name,
                    "active": True,
                    "must_change_profile": True,
                }
            ).execute()
            role_id = self._role_id(payload.role)
            self.client.table("user_store_roles").insert(
                {
                    "user_id": str(auth_user_id),
                    "store_id": str(payload.store_id),
                    "role_id": role_id,
                }
            ).execute()
        except Exception as exc:
            if self._is_duplicate_error(exc):
                self._cleanup_created_user(auth_user_id, payload.store_id)
                raise UserAlreadyExistsError("Já existe um usuário com este e-mail ou vínculo.") from exc
            self._cleanup_created_user(auth_user_id, payload.store_id)
            raise

        created = self._get_user(auth_user_id, payload.store_id)
        if created is None:
            raise UserNotFoundError("O usuário foi criado, mas não foi localizado na loja.")
        return created

    def update(
        self,
        user_id: UUID,
        target_user_id: UUID,
        store_id: UUID,
        payload: UserUpdate,
    ) -> UserRead:
        self._assert_manager(user_id, store_id)
        current = self._get_user(target_user_id, store_id)
        if current is None:
            raise UserNotFoundError("O usuário não pertence à loja informada.")

        next_role = payload.role or current.role
        next_active = payload.active if payload.active is not None else current.active
        if (
            current.role == UserRole.MANAGER
            and (next_role != UserRole.MANAGER or not next_active)
            and self._active_manager_count(store_id, excluding=target_user_id) == 0
        ):
            raise UserStateError("A loja precisa manter pelo menos um gerente ativo.")

        if payload.name is not None or payload.active is not None:
            changes = {}
            if payload.name is not None:
                changes["name"] = payload.name
            if payload.active is not None:
                changes["active"] = payload.active
            response = (
                self.client.table("users")
                .update(changes)
                .eq("id", str(target_user_id))
                .select(self._select)
                .single()
                .execute()
            )
            if not response.data:
                raise UserNotFoundError("O usuário não foi localizado.")

        if payload.role is not None and payload.role != current.role:
            role_id = self._role_id(payload.role)
            self.client.table("user_store_roles").delete().eq(
                "user_id", str(target_user_id)
            ).eq("store_id", str(store_id)).execute()
            self.client.table("user_store_roles").insert(
                {
                    "user_id": str(target_user_id),
                    "store_id": str(store_id),
                    "role_id": role_id,
                }
            ).execute()

        updated = self._get_user(target_user_id, store_id)
        if updated is None:
            raise UserNotFoundError("O usuário atualizado não foi localizado.")
        return updated

    def _assert_manager(self, user_id: UUID, store_id: UUID) -> None:
        response = (
            self.client.table("user_store_roles")
            .select("store_id,roles!inner(slug)")
            .eq("user_id", str(user_id))
            .eq("store_id", str(store_id))
            .execute()
        )
        for row in response.data or []:
            role = self._nested_dict(row.get("roles"))
            if role.get("slug") == UserRole.MANAGER.value:
                return
        raise UserAuthorizationError("Somente gestores podem administrar os usuários da loja.")

    def _get_user(self, user_id: UUID, store_id: UUID) -> UserRead | None:
        response = (
            self.client.table("user_store_roles")
            .select(
                "store_id,users!inner(id,email,name,active,must_change_profile,created_at,updated_at),"
                "roles!inner(slug)"
            )
            .eq("store_id", str(store_id))
            .eq("user_id", str(user_id))
            .limit(1)
            .execute()
        )
        if not response.data:
            return None
        return self._to_schema(response.data[0], store_id)

    def _email_exists(self, email: str) -> bool:
        response = (
            self.client.table("users")
            .select("id")
            .eq("email", email)
            .limit(1)
            .execute()
        )
        return bool(response.data)

    def _role_id(self, role: UserRole) -> str:
        response = (
            self.client.table("roles")
            .select("id")
            .eq("slug", role.value)
            .single()
            .execute()
        )
        if not response.data:
            raise RuntimeError("O papel solicitado não está configurado no banco.")
        return response.data["id"]

    def _active_manager_count(self, store_id: UUID, excluding: UUID | None = None) -> int:
        response = (
            self.client.table("user_store_roles")
            .select("user_id,users!inner(active),roles!inner(slug)")
            .eq("store_id", str(store_id))
            .execute()
        )
        count = 0
        for row in response.data or []:
            if excluding is not None and str(row.get("user_id")) == str(excluding):
                continue
            role = self._nested_dict(row.get("roles"))
            user = self._nested_dict(row.get("users"))
            if role.get("slug") == UserRole.MANAGER.value and user.get("active") is True:
                count += 1
        return count

    def _cleanup_created_user(self, user_id: UUID | None, store_id: UUID) -> None:
        if user_id is None:
            return
        try:
            self.client.table("user_store_roles").delete().eq("user_id", str(user_id)).eq(
                "store_id", str(store_id)
            ).execute()
            self.client.table("users").delete().eq("id", str(user_id)).execute()
        except Exception:
            logger.warning("Falha ao remover perfil durante rollback de usuário", exc_info=True)
        try:
            self.client.auth.admin.delete_user(str(user_id))
        except Exception:
            logger.warning("Falha ao remover Auth durante rollback de usuário", exc_info=True)

    @classmethod
    def _to_schema(cls, row: dict, store_id: UUID) -> UserRead:
        user = cls._nested_dict(row.get("users"))
        role = cls._nested_dict(row.get("roles"))
        return UserRead(
            id=user["id"],
            store_id=store_id,
            email=user["email"],
            name=user["name"],
            active=user["active"],
            must_change_profile=user["must_change_profile"],
            role=role["slug"],
            created_at=user["created_at"],
            updated_at=user["updated_at"],
        )

    @staticmethod
    def _nested_dict(value: object) -> dict:
        if isinstance(value, list):
            return value[0] if value and isinstance(value[0], dict) else {}
        return value if isinstance(value, dict) else {}

    @staticmethod
    def _uuid_from_auth_user(auth_user: object | None) -> UUID | None:
        raw_id = getattr(auth_user, "id", None)
        if raw_id is None:
            return None
        try:
            return UUID(str(raw_id))
        except ValueError:
            return None

    @staticmethod
    def _is_duplicate_error(exc: Exception) -> bool:
        message = str(exc).lower()
        return "duplicate" in message or "already registered" in message or "unique" in message
