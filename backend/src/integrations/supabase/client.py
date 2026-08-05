"""Cliente administrativo do Supabase.

O cliente usa a service role somente no processo do backend. O frontend nunca
deve importar este módulo nem receber essa chave.
"""

from functools import lru_cache

from supabase import Client, create_client

from ...core.config import settings


class SupabaseConfigurationError(RuntimeError):
    """Indica que as credenciais obrigatórias do Supabase não estão configuradas."""


@lru_cache(maxsize=1)
def get_supabase_admin_client() -> Client:
    """Cria e reutiliza o cliente privilegiado do backend.

    A criação é tardia para que testes de rotas locais, como o health check,
    não dependam de uma conexão configurada. A service role bypassa RLS e por
    isso deve permanecer exclusivamente neste processo confiável.
    """

    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise SupabaseConfigurationError(
            "SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY são obrigatórias para usar o banco."
        )

    return create_client(settings.supabase_url, settings.supabase_service_role_key)
