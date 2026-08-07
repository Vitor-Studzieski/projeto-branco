import { createBrowserClient } from "@supabase/ssr";
import type { SupabaseClient } from "@supabase/supabase-js";

let browserClient: SupabaseClient | undefined;

function getPublicEnv() {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const publishableKey = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;

  if (!url) {
    throw new Error("NEXT_PUBLIC_SUPABASE_URL não está configurada no frontend.");
  }
  if (!publishableKey) {
    throw new Error("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY não está configurada no frontend.");
  }

  return { url, publishableKey };
}

export function createClient(): SupabaseClient {
  if (!browserClient) {
    const { url, publishableKey } = getPublicEnv();
    browserClient = createBrowserClient(
      url,
      publishableKey,
    );
  }

  return browserClient;
}
