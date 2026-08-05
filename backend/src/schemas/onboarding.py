"""Contratos da configuração inicial do sistema."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BootstrapRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=8, max_length=72)
    store_name: str = Field(min_length=2, max_length=120)

    @field_validator("name", "store_name")
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("O campo precisa ter pelo menos dois caracteres.")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if "@" not in value or value.startswith("@") or value.endswith("@"):
            raise ValueError("Informe um e-mail válido.")
        return value


class BootstrapResponse(BaseModel):
    user_id: UUID
    store_id: UUID
    email: str
    store_name: str
    message: str = "Configuração inicial concluída."


class BootstrapRepositoryError(RuntimeError):
    """Falha na criação coordenada do usuário inicial."""


class BootstrapAlreadyCompletedError(BootstrapRepositoryError):
    """Já existe um perfil de aplicação e o bootstrap não pode ser repetido."""


class BootstrapAuthCreationError(BootstrapRepositoryError):
    """O Supabase Auth não retornou o usuário criado."""


class OnboardingError(RuntimeError):
    """Erro de configuração ou autenticação do onboarding."""


class SetupNotConfiguredError(OnboardingError):
    """O token de configuração inicial ainda não foi definido no backend."""


class InvalidSetupTokenError(OnboardingError):
    """Token informado para o primeiro setup é inválido."""


class BootstrapResult(BootstrapResponse):
    """Resultado interno e resposta pública sem senha."""
