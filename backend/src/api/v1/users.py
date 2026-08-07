"""Rotas autenticadas de administração de usuários."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ...repositories.users import (
    UserAlreadyExistsError,
    UserAuthorizationError,
    UserNotFoundError,
    UserStateError,
)
from ...schemas.users import UserCreate, UserRead, UserUpdate
from ...services.users import UserService, UserValidationError
from .dependencies import CurrentUser, get_current_user, get_user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserRead])
def list_users(
    store_id: UUID = Query(...),  # noqa: B008
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: UserService = Depends(get_user_service),  # noqa: B008
) -> list[UserRead]:
    try:
        return service.list_for_manager(current_user.id, store_id)
    except UserAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: UserService = Depends(get_user_service),  # noqa: B008
) -> UserRead:
    try:
        return service.create(current_user.id, payload)
    except UserAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except UserAlreadyExistsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except UserValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.patch("/{target_user_id}", response_model=UserRead)
def update_user(
    target_user_id: UUID,
    payload: UserUpdate,
    store_id: UUID = Query(...),  # noqa: B008
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: UserService = Depends(get_user_service),  # noqa: B008
) -> UserRead:
    try:
        return service.update(current_user.id, target_user_id, store_id, payload)
    except UserAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except UserStateError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except UserValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
