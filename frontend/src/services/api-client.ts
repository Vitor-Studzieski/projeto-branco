import { createClient as createSupabaseClient } from "../integrations/supabase/client";
import type {
  BootstrapFirstManager,
  BootstrapResult,
  RequisitionCreate,
  RequisitionRead,
  ManagerDecisionCreate,
} from "../types/requisitions";
import type { ProductCreate, ProductRead } from "../types/catalog";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function getApiUrl() {
  const value = process.env.NEXT_PUBLIC_API_URL ?? "/api";
  return value.replace(/\/$/, "");
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const {
    data: { session },
  } = await createSupabaseClient().auth.getSession();

  if (!session?.access_token) {
    throw new ApiError("Sessão expirada. Faça login novamente.", 401);
  }

  const response = await fetch(`${getApiUrl()}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      Authorization: `Bearer ${session.access_token}`,
      ...init?.headers,
    },
  });

  if (!response.ok) {
    let message = `A API retornou HTTP ${response.status}.`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) message = body.detail;
    } catch {
      // Mantém a mensagem HTTP quando a resposta não é JSON.
    }
    throw new ApiError(message, response.status);
  }

  return (await response.json()) as T;
}

export function listRequisitions(storeId?: string) {
  const query = storeId ? `?store_id=${encodeURIComponent(storeId)}` : "";
  return apiFetch<RequisitionRead[]>(`/v1/requisitions${query}`);
}

export function createRequisition(payload: RequisitionCreate) {
  return apiFetch<RequisitionRead>("/v1/requisitions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function sendRequisition(requisitionId: string) {
  return apiFetch<RequisitionRead>(`/v1/requisitions/${requisitionId}/send`, {
    method: "POST",
  });
}

export function decideRequisition(
  requisitionId: string,
  payload: ManagerDecisionCreate,
) {
  return apiFetch<RequisitionRead>(`/v1/requisitions/${requisitionId}/decision`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listProducts(storeId: string) {
  return apiFetch<ProductRead[]>(`/v1/products?store_id=${encodeURIComponent(storeId)}`);
}

export function createProduct(payload: ProductCreate) {
  return apiFetch<ProductRead>("/v1/products", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function bootstrapFirstManager(
  payload: BootstrapFirstManager,
): Promise<BootstrapResult> {
  const response = await fetch(`${getApiUrl()}/v1/onboarding/bootstrap`, {
    method: "POST",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      "X-Initial-Setup-Token": payload.setup_token,
    },
    body: JSON.stringify({
      name: payload.name,
      email: payload.email,
      password: payload.password,
      store_name: payload.store_name,
    }),
  });

  if (!response.ok) {
    let message = `A API retornou HTTP ${response.status}.`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) message = body.detail;
    } catch {
      // Mantém a mensagem HTTP quando a resposta não é JSON.
    }
    throw new ApiError(message, response.status);
  }

  return (await response.json()) as BootstrapResult;
}
