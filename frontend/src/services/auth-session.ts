import { createClient as createSupabaseClient } from "../integrations/supabase/client";
import type { Session } from "@supabase/supabase-js";

let refreshInFlight: Promise<Session> | null = null;

export function isFutureJwtError(error: unknown): boolean {
  const message =
    error instanceof Error
      ? error.message
      : typeof error === "object" && error !== null && "message" in error
        ? String(error.message)
        : String(error ?? "");
  return /jwt\s+issued\s+at\s+future/i.test(message);
}

export async function refreshAuthSession(): Promise<Session> {
  if (refreshInFlight) return refreshInFlight;

  refreshInFlight = (async () => {
    const { data, error } = await createSupabaseClient().auth.refreshSession();
    if (error) throw new Error(`Não foi possível renovar a sessão: ${error.message}`);
    if (!data.session) throw new Error("A sessão expirou. Faça login novamente.");
    return data.session;
  })().finally(() => {
    refreshInFlight = null;
  });

  return refreshInFlight;
}
