import { createClient as createSupabaseClient } from "../integrations/supabase/client";
import { isFutureJwtError, refreshAuthSession } from "./auth-session";
import type { UserRole } from "../types/catalog";
export type StoreContext = {
  id: string;
  name: string;
  timezone: string;
  role: UserRole;
};

type MembershipRow = {
  store_id: string;
  stores: { id: string; name: string; timezone: string } | { id: string; name: string; timezone: string }[] | null;
  roles: { slug: UserRole } | { slug: UserRole }[] | null;
};

export async function getCurrentStore(): Promise<StoreContext | null> {
  const supabase = createSupabaseClient();
  let { data, error } = await supabase
    .from("user_store_roles")
    .select("store_id, stores!inner(id,name,timezone), roles!inner(slug)")
    .limit(1)
    .maybeSingle();

  if (isFutureJwtError(error)) {
    await refreshAuthSession();
    ({ data, error } = await supabase
      .from("user_store_roles")
      .select("store_id, stores!inner(id,name,timezone), roles!inner(slug)")
      .limit(1)
      .maybeSingle());
  }

  if (error) throw new Error(`Não foi possível carregar a loja: ${error.message}`);
  const row = data as MembershipRow | null;
  const store = Array.isArray(row?.stores) ? row.stores[0] : row?.stores;
  const roles = Array.isArray(row?.roles) ? row.roles[0] : row?.roles;
  if (!store || !roles) return null;
  return { ...store, role: roles.slug };
}

export async function getCurrentProfile(userId: string): Promise<{ name: string } | null> {
  const supabase = createSupabaseClient();
  let { data, error } = await supabase
    .from("users")
    .select("name")
    .eq("id", userId)
    .maybeSingle();

  if (isFutureJwtError(error)) {
    await refreshAuthSession();
    ({ data, error } = await supabase
      .from("users")
      .select("name")
      .eq("id", userId)
      .maybeSingle());
  }

  if (error) throw new Error(`Não foi possível carregar o perfil: ${error.message}`);
  return data as { name: string } | null;
}
