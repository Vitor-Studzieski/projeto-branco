"""Clientes e adaptadores do Supabase usados pelo backend."""

from .client import SupabaseConfigurationError, get_supabase_admin_client

__all__ = ["SupabaseConfigurationError", "get_supabase_admin_client"]
