import { createClient as createSupabaseClient } from "../integrations/supabase/client";

export type StoreContext = {
  id: string;
  name: string;
  timezone: string;
};

export type CatalogProduct = {
  id: string;
  sku: string;
  name: string;
};

type MembershipRow = {
  store_id: string;
  stores: StoreContext | StoreContext[] | null;
};

export async function getCurrentStore(): Promise<StoreContext | null> {
  const { data, error } = await createSupabaseClient()
    .from("user_store_roles")
    .select("store_id, stores!inner(id,name,timezone)")
    .limit(1)
    .maybeSingle();

  if (error) throw new Error(`Não foi possível carregar a loja: ${error.message}`);
  const row = data as MembershipRow | null;
  const store = Array.isArray(row?.stores) ? row.stores[0] : row?.stores;
  return store ?? null;
}

export async function listActiveProducts(storeId: string): Promise<CatalogProduct[]> {
  const { data, error } = await createSupabaseClient()
    .from("products")
    .select("id,sku,name")
    .eq("store_id", storeId)
    .eq("active", true)
    .order("name");

  if (error) throw new Error(`Não foi possível carregar o catálogo: ${error.message}`);
  return (data ?? []) as CatalogProduct[];
}

export async function getCurrentProfile(): Promise<{ name: string } | null> {
  const { data, error } = await createSupabaseClient()
    .from("users")
    .select("name")
    .maybeSingle();

  if (error) throw new Error(`Não foi possível carregar o perfil: ${error.message}`);
  return data as { name: string } | null;
}
