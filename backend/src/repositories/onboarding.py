"""Provisionamento inicial usando Supabase Auth Admin e PostgreSQL Cloud."""

from __future__ import annotations

import logging
from typing import Protocol
from uuid import UUID

from supabase import Client

from ..schemas.onboarding import (
    BootstrapAlreadyCompletedError,
    BootstrapAuthCreationError,
    BootstrapRequest,
    BootstrapResult,
)

logger = logging.getLogger(__name__)


class OnboardingRepository(Protocol):
    def bootstrap(self, payload: BootstrapRequest) -> BootstrapResult:
        """Cria Auth, perfil, loja e vínculo inicial."""


class SupabaseOnboardingRepository:
    def __init__(self, client: Client):
        self.client = client

    def bootstrap(self, payload: BootstrapRequest) -> BootstrapResult:
        if self._application_user_exists():
            raise BootstrapAlreadyCompletedError(
                "A configuração inicial já foi concluída."
            )

        auth_response = self.client.auth.admin.create_user(
            {
                "email": payload.email,
                "password": payload.password,
                "email_confirm": True,
            }
        )
        auth_user = getattr(auth_response, "user", None)
        user_id = self._uuid_from_auth_user(auth_user)
        if user_id is None:
            raise BootstrapAuthCreationError(
                "O Supabase Auth não retornou o usuário criado."
            )

        store_id: UUID | None = None
        try:
            if self._application_user_exists():
                raise BootstrapAlreadyCompletedError(
                    "A configuração inicial já foi concluída."
                )

            store_response = (
                self.client.table("stores")
                .insert({"name": payload.store_name, "timezone": "America/Sao_Paulo"})
                .select("id,name")
                .single()
                .execute()
            )
            store_id = UUID(str(store_response.data["id"]))

            role_response = (
                self.client.table("roles")
                .select("id")
                .eq("slug", "manager")
                .single()
                .execute()
            )
            role_id = role_response.data["id"]

            self.client.table("users").insert(
                {
                    "id": str(user_id),
                    "email": payload.email,
                    "name": payload.name,
                    "active": True,
                    "must_change_profile": False,
                }
            ).execute()
            self.client.table("user_store_roles").insert(
                {
                    "user_id": str(user_id),
                    "store_id": str(store_id),
                    "role_id": role_id,
                }
            ).execute()
        except Exception:
            self._cleanup_partial_bootstrap(user_id, store_id)
            raise

        return BootstrapResult(
            user_id=user_id,
            store_id=store_id,
            email=payload.email,
            store_name=payload.store_name,
        )

    def _application_user_exists(self) -> bool:
        response = self.client.table("users").select("id").limit(1).execute()
        return bool(response.data)

    def _cleanup_partial_bootstrap(self, user_id: UUID, store_id: UUID | None) -> None:
        if store_id is not None:
            self.client.table("stores").delete().eq("id", str(store_id)).execute()
        try:
            self.client.auth.admin.delete_user(str(user_id))
        except Exception:
            # A cleanup failure must not hide the original provisioning error.
            logger.warning("Falha ao remover usuário Auth durante rollback do bootstrap", exc_info=True)

    @staticmethod
    def _uuid_from_auth_user(auth_user: object | None) -> UUID | None:
        raw_id = getattr(auth_user, "id", None)
        if raw_id is None:
            return None
        try:
            return UUID(str(raw_id))
        except ValueError:
            return None
