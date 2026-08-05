import pytest

from src.core.config import settings
from src.integrations.supabase.client import (
    SupabaseConfigurationError,
    get_supabase_admin_client,
)


def test_admin_client_requires_server_credentials(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", "")
    monkeypatch.setattr(settings, "supabase_service_role_key", "")
    get_supabase_admin_client.cache_clear()

    with pytest.raises(SupabaseConfigurationError):
        get_supabase_admin_client()

    get_supabase_admin_client.cache_clear()
