"""Casos de uso para gestão da equipe."""

from uuid import UUID

from ..repositories.users import UserRepository
from ..schemas.users import UserCreate, UserRead, UserUpdate


class UserValidationError(ValueError):
    """Entrada de equipe inválida para a regra de negócio."""


class UserService:
    def __init__(self, repository: UserRepository):
        self.repository = repository

    def list_for_manager(self, user_id: UUID, store_id: UUID) -> list[UserRead]:
        return self.repository.list_for_manager(user_id, store_id)

    def create(self, user_id: UUID, payload: UserCreate) -> UserRead:
        if not payload.name.strip() or not payload.email.strip():
            raise UserValidationError("Nome e e-mail são obrigatórios.")
        return self.repository.create(user_id, payload)

    def update(
        self,
        user_id: UUID,
        target_user_id: UUID,
        store_id: UUID,
        payload: UserUpdate,
    ) -> UserRead:
        if payload.name is None and payload.active is None and payload.role is None:
            raise UserValidationError("Informe ao menos uma alteração para o usuário.")
        return self.repository.update(user_id, target_user_id, store_id, payload)
