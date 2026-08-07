"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { createClient as createSupabaseClient } from "../../integrations/supabase/client";
import {
  ApiError,
  createProduct,
  createRequisition,
  listProducts,
  listRequisitions,
  sendRequisition,
} from "../../services/api-client";
import {
  getCurrentProfile,
  getCurrentStore,
} from "../../services/catalog-service";
import DecisionModal from "../requisitions/decision-modal";
import InventoryCountPanel from "../inventory/inventory-count-panel";
import ProductImportModal, {
  type ProductImportResult,
  type ProductImportRow,
} from "../catalog/product-import-modal";
import ReceivingPanel from "../receiving/receiving-panel";
import UserManagementPanel from "../users/user-management-panel";
import type { ProductRead } from "../../types/catalog";
import type { RequisitionRead, RequisitionStatus } from "../../types/requisitions";

type RequestStatus = "Em análise" | "Aprovado" | "Recebido" | "Recusado" | "Rascunho";

type DashboardRequest = {
  requisitionId: string;
  requisitionItemId: string;
  product: string;
  quantity: string;
  date: string;
  status: RequestStatus;
  tone: string;
};

const navigation = [
  { label: "Visão geral", icon: "⌂" },
  { label: "Solicitações", icon: "▣" },
  { label: "Estoque", icon: "◫" },
  { label: "Contagem mensal", icon: "✓" },
  { label: "Pedidos", icon: "↗" },
  { label: "Usuários", icon: "♙" },
];

function statusPresentation(status: RequisitionStatus): Pick<DashboardRequest, "status" | "tone"> {
  switch (status) {
    case "approved":
    case "partially_approved":
      return { status: "Aprovado", tone: "success" };
    case "fulfilled":
      return { status: "Recebido", tone: "neutral" };
    case "rejected":
    case "cancelled":
      return { status: "Recusado", tone: "neutral" };
    case "draft":
      return { status: "Rascunho", tone: "neutral" };
    default:
      return { status: "Em análise", tone: "warning" };
  }
}

function formatRequestDate(value: string): string {
  return new Intl.DateTimeFormat("pt-BR", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

function mapRequisitionToRows(
  requisition: RequisitionRead,
  products: ProductRead[],
): DashboardRequest[] {
  const productNames = new Map(products.map((product) => [product.id, product.name]));
  const presentation = statusPresentation(requisition.status);

  return requisition.items.map((item) => ({
    requisitionId: requisition.id,
    requisitionItemId: item.id,
    product: productNames.get(item.product_id) ?? item.product_name ?? "Produto do catálogo",
    quantity: `${new Intl.NumberFormat("pt-BR").format(item.requested_units)} un.`,
    date: formatRequestDate(requisition.created_at),
    ...presentation,
  }));
}

function displayNameFromEmail(email?: string | null): string {
  const localPart = email?.split("@", 1)[0]?.trim();
  const firstName = localPart?.split(/[._-]/, 1)[0]?.trim();
  if (!firstName) return "Usuário";
  return firstName.charAt(0).toUpperCase() + firstName.slice(1);
}

function initialsFromName(name: string): string {
  const initials = name
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part.charAt(0))
    .join("")
    .toUpperCase();
  return initials || "US";
}

export default function Home() {
  const router = useRouter();
  const [active, setActive] = useState("Visão geral");
  const [showRequest, setShowRequest] = useState(false);
  const [showProductForm, setShowProductForm] = useState(false);
  const [showImportForm, setShowImportForm] = useState(false);
  const [displayName, setDisplayName] = useState("Usuário");
  const [storeName, setStoreName] = useState("Loja 1");
  const [storeId, setStoreId] = useState<string | null>(null);
  const [isManager, setIsManager] = useState(false);
  const [products, setProducts] = useState<ProductRead[]>([]);
  const [pendingRequisitions, setPendingRequisitions] = useState<RequisitionRead[]>([]);
  const [selectedRequisition, setSelectedRequisition] = useState<RequisitionRead | null>(null);
  const [recentRequests, setRecentRequests] = useState<DashboardRequest[]>([]);
  const [authError, setAuthError] = useState<string | null>(null);
  const [selectedProductId, setSelectedProductId] = useState("");
  const [requestedUnits, setRequestedUnits] = useState("");
  const [requestNotes, setRequestNotes] = useState("");
  const [requestFormError, setRequestFormError] = useState<string | null>(null);
  const [isSubmittingRequest, setIsSubmittingRequest] = useState(false);
  const [productSku, setProductSku] = useState("");
  const [productName, setProductName] = useState("");
  const [productFormError, setProductFormError] = useState<string | null>(null);
  const [isSubmittingProduct, setIsSubmittingProduct] = useState(false);

  useEffect(() => {
    let isMounted = true;
    const supabase = createSupabaseClient();

    async function loadAuthenticatedDashboard() {
      const {
        data: { user },
      } = await supabase.auth.getUser();

      if (!user) {
        router.replace("/login");
        return;
      }

      const fallbackName =
        (typeof user.user_metadata?.full_name === "string" && user.user_metadata.full_name.trim()) ||
        (typeof user.user_metadata?.name === "string" && user.user_metadata.name.trim()) ||
        displayNameFromEmail(user.email);
      setDisplayName(fallbackName);

      try {
        const [store, profile] = await Promise.all([getCurrentStore(), getCurrentProfile(user.id)]);
        if (!isMounted) return;

        if (!store) {
          setAuthError("Sua conta ainda não foi vinculada a uma loja. Fale com o gestor.");
          return;
        }

        setStoreId(store.id);
        setStoreName(store.name);
        setIsManager(store.role === "manager");
        setDisplayName(profile?.name?.trim() || fallbackName);

        const [catalog, serverRequests] = await Promise.all([
          listProducts(store.id),
          listRequisitions(store.id),
        ]);
        if (!isMounted) return;

        setProducts(catalog);
        setSelectedProductId((current) => current || catalog[0]?.id || "");
        setPendingRequisitions(
          serverRequests.filter((requisition) => ["sent", "under_review"].includes(requisition.status)),
        );
        setRecentRequests(
          serverRequests.flatMap((requisition) => mapRequisitionToRows(requisition, catalog)),
        );
      } catch (cause) {
        if (!isMounted) return;
        setAuthError(cause instanceof Error ? cause.message : "Não foi possível carregar a operação.");
      }
    }

    void loadAuthenticatedDashboard();
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event) => {
      if (event === "SIGNED_OUT") router.replace("/login");
    });

    return () => {
      isMounted = false;
      subscription.unsubscribe();
    };
  }, [router]);

  async function handleSignOut() {
    await createSupabaseClient().auth.signOut();
    router.replace("/login");
  }

  async function handleCreateRequest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setRequestFormError(null);

    const units = Number(requestedUnits);
    if (!storeId || !selectedProductId) {
      setRequestFormError("Selecione uma loja e um produto antes de continuar.");
      return;
    }
    if (!Number.isInteger(units) || units <= 0) {
      setRequestFormError("Informe uma quantidade inteira maior que zero.");
      return;
    }

    setIsSubmittingRequest(true);
    try {
      const created = await createRequisition({
        store_id: storeId,
        priority: "normal",
        notes: requestNotes.trim() || null,
        items: [{ product_id: selectedProductId, requested_units: units }],
      });
      const sent = await sendRequisition(created.id);
      if (isManager) setPendingRequisitions((current) => [sent, ...current]);
      setRecentRequests((current) => [
        ...mapRequisitionToRows(sent, products),
        ...current,
      ]);
      setRequestedUnits("");
      setRequestNotes("");
      setShowRequest(false);
    } catch (cause) {
      setRequestFormError(cause instanceof Error ? cause.message : "Não foi possível criar a solicitação.");
    } finally {
      setIsSubmittingRequest(false);
    }
  }

  async function handleCreateProduct(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setProductFormError(null);

    if (!storeId) {
      setProductFormError("A loja atual não está disponível.");
      return;
    }

    setIsSubmittingProduct(true);
    try {
      const created = await createProduct({
        store_id: storeId,
        sku: productSku,
        name: productName,
      });
      setProducts((current) => [...current, created].sort((a, b) => a.name.localeCompare(b.name)));
      setSelectedProductId((current) => current || created.id);
      setProductSku("");
      setProductName("");
      setShowProductForm(false);
    } catch (cause) {
      setProductFormError(cause instanceof Error ? cause.message : "Não foi possível cadastrar o produto.");
    } finally {
      setIsSubmittingProduct(false);
    }
  }

  async function handleImportProducts(rows: ProductImportRow[]): Promise<ProductImportResult> {
    if (!storeId) throw new Error("A loja atual não está disponível.");

    const created: ProductRead[] = [];
    const failed: ProductImportResult["failed"] = [];
    let skipped = 0;

    for (const row of rows) {
      try {
        const product = await createProduct({
          store_id: storeId,
          sku: row.sku,
          name: row.name,
          ...(row.reorder_lead_time_days === undefined
            ? {}
            : { reorder_lead_time_days: row.reorder_lead_time_days }),
          ...(row.safety_coverage_days === undefined
            ? {}
            : { safety_coverage_days: row.safety_coverage_days }),
        });
        created.push(product);
      } catch (cause) {
        if (cause instanceof ApiError && cause.status === 409) {
          skipped += 1;
          continue;
        }
        failed.push({
          rowNumber: row.rowNumber,
          sku: row.sku,
          message: cause instanceof Error ? cause.message : "Não foi possível cadastrar esta linha.",
        });
      }
    }

    if (created.length) {
      setProducts((current) => [...current, ...created].sort((a, b) => a.name.localeCompare(b.name)));
      setSelectedProductId((current) => current || created[0].id);
    }

    return { created: created.length, skipped, failed };
  }

  function handleDecisionSaved(updated: RequisitionRead) {
    setPendingRequisitions((current) => current.filter((item) => item.id !== updated.id));
    setRecentRequests((current) => [
      ...current.filter((item) => item.requisitionId !== updated.id),
      ...mapRequisitionToRows(updated, products),
    ]);
    setSelectedRequisition(null);
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand-lockup">
          <div className="brand-mark">R</div>
          <div>
            <p className="brand-name">Rotisseria</p>
            <p className="brand-subtitle">Controle de embalagens</p>
          </div>
        </div>

        <div className="store-switcher">
          <span className="store-dot" />
          <span>{storeName} · {isManager ? "Gestão" : "Operação"}</span>
          <span className="chevron">⌄</span>
        </div>

        <nav className="main-nav" aria-label="Navegação principal">
          <span className="nav-label">Menu principal</span>
          {navigation.filter((item) => item.label !== "Usuários" || isManager).map((item) => (
            <button
              className={`nav-item ${active === item.label ? "active" : ""}`}
              key={item.label}
              onClick={() => setActive(item.label)}
              type="button"
            >
              <span className="nav-icon" aria-hidden="true">{item.icon}</span>
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="help-card">
            <span className="help-icon">?</span>
            <div>
              <strong>Precisa de ajuda?</strong>
              <span>Fale com o gestor</span>
            </div>
          </div>
          <div className="user-chip">
            <div className="avatar">{initialsFromName(displayName)}</div>
            <div className="user-details">
              <strong>{displayName}</strong>
              <span>{isManager ? "Gestor da loja" : "Operação da loja"}</span>
            </div>
            <button className="sign-out-button" onClick={handleSignOut} type="button">Sair</button>
          </div>
        </div>
      </aside>

      <section className="content-area">
        <header className="topbar">
          <div className="breadcrumb"><span>{storeName}</span><b>/</b><strong>{active}</strong></div>
          <div className="top-actions">
            <button className="icon-button" aria-label="Notificações" type="button">♢<span className="notification-dot" /></button>
            <div className="date-label">04 de agosto de 2026 <span>⌄</span></div>
          </div>
        </header>

        <div className="page-content">
          <div className="welcome-row">
            <div>
              <p className="eyebrow">TERÇA-FEIRA, 04 DE AGOSTO</p>
              <h1>Bom dia, {displayName} <span>✦</span></h1>
              <p className="intro">Aqui está o resumo do controle de embalagens da cozinha.</p>
            </div>
            {isManager ? (
              <button className="primary-button" onClick={() => setShowImportForm(true)} type="button">
                <span>↥</span> Importar planilha
              </button>
            ) : (
              <button className="primary-button" onClick={() => setShowRequest(true)} type="button">
                <span>＋</span> Fazer solicitação
              </button>
            )}
          </div>

          {authError ? <div className="integration-banner" role="status">{authError}</div> : null}

          {active === "Contagem mensal" ? <InventoryCountPanel storeId={storeId ?? ""} /> : null}
          {active === "Pedidos" ? <ReceivingPanel storeId={storeId ?? ""} /> : null}
          {active === "Usuários" && isManager ? <UserManagementPanel storeId={storeId ?? ""} /> : null}

          {!products.length ? <div className="notice-banner">
            <div className="notice-symbol">!</div>
            <div><strong>Catálogo ainda vazio</strong><span>Cadastre as embalagens para começar a receber solicitações.</span></div>
            {isManager ? <button type="button" onClick={() => setShowProductForm(true)}>Cadastrar produto <span>→</span></button> : null}
          </div> : null}

          <div className="stats-grid">
            <article className="stat-card">
              <div className="stat-top"><span>Solicitações abertas</span><span className="stat-icon blue">▣</span></div>
              <div className="stat-value">{recentRequests.filter((request) => request.status === "Em análise").length}</div>
              <div className="stat-caption"><span className="trend neutral-trend">→</span> carregadas da API</div>
            </article>
            <article className="stat-card">
              <div className="stat-top"><span>Produtos cadastrados</span><span className="stat-icon green">◫</span></div>
              <div className="stat-value">{products.length}</div>
              <div className="stat-caption"><span className="trend neutral-trend">→</span> catálogo ativo</div>
            </article>
            <article className="stat-card">
              <div className="stat-top"><span>Recomendações</span><span className="stat-icon orange">!</span></div>
              <div className="stat-value">—</div>
              <div className="stat-caption"><span className="trend neutral-trend">→</span> disponíveis após a contagem</div>
            </article>
          </div>

          <div className="section-heading">
            <div><h2>Solicitações recentes</h2><p>Acompanhe o andamento dos seus pedidos.</p></div>
            <button className="text-button" type="button" onClick={() => setActive("Solicitações")}>Ver todas <span>→</span></button>
          </div>

          <div className="table-card">
            <div className="table-header table-grid"><span>Produto</span><span>Quantidade</span><span>Solicitado em</span><span>Status</span><span /></div>
            {recentRequests.map((request) => (
              <div className="table-row table-grid" key={`${request.product}-${request.date}`}>
                <div className="product-cell"><span className="product-thumb">▥</span><strong>{request.product}</strong></div>
                <span>{request.quantity}</span>
                <span className="muted">{request.date}</span>
                <span className={`status-pill ${request.tone}`}><i />{request.status}</span>
                <button className="row-action" aria-label={`Abrir solicitação de ${request.product}`} disabled={!isManager || !pendingRequisitions.some((item) => item.id === request.requisitionId)} onClick={() => setSelectedRequisition(pendingRequisitions.find((item) => item.id === request.requisitionId) ?? null)} type="button">···</button>
              </div>
            ))}
          </div>

          <div className="bottom-grid">
            <article className="simple-card stock-card">
              <div className="section-heading compact"><div><h2>Catálogo de produtos</h2><p>Embalagens disponíveis para solicitação.</p></div>{isManager ? <button className="text-button" onClick={() => setShowProductForm(true)} type="button">Adicionar <span>＋</span></button> : null}</div>
              {products.length ? products.slice(0, 3).map((product) => <div className="attention-item" key={product.id}><span className="product-thumb">▥</span><div><strong>{product.name}</strong><span>{product.sku}</span></div><span className="low-badge neutral-badge">Ativo</span></div>) : <p className="empty-state">Nenhum produto cadastrado. O gestor pode adicionar a primeira embalagem.</p>}
            </article>
            <article className="simple-card quick-card">
              <div className="quick-icon">✦</div><div><h2>Próximo passo</h2><p>Complete a contagem mensal para atualizar suas recomendações de compra.</p><button className="secondary-button" onClick={() => setActive("Contagem mensal")} type="button">Abrir contagem <span>→</span></button></div>
            </article>
          </div>
        </div>
      </section>

      {showRequest ? <div className="modal-backdrop" role="presentation" onClick={() => setShowRequest(false)}><form className="request-modal" role="dialog" aria-modal="true" aria-labelledby="request-title" onClick={(event) => event.stopPropagation()} onSubmit={handleCreateRequest}><button className="modal-close" onClick={() => setShowRequest(false)} aria-label="Fechar" type="button">×</button><p className="eyebrow">NOVA SOLICITAÇÃO</p><h2 id="request-title">O que a cozinha precisa?</h2><p className="modal-copy">Selecione uma embalagem e informe a quantidade desejada.</p><label>Produto<select autoFocus onChange={(event) => setSelectedProductId(event.target.value)} value={selectedProductId}><option value="">Selecione um produto</option>{products.map((product) => <option key={product.id} value={product.id}>{product.name} · {product.sku}</option>)}</select></label><div className="modal-product"><span className="product-thumb">▥</span><div><strong>{products.find((product) => product.id === selectedProductId)?.name ?? "Nenhum produto selecionado"}</strong><span>{products.length ? "Disponível no catálogo" : "Cadastre produtos para começar"}</span></div><input className="quantity-input" aria-label="Quantidade" min="1" onChange={(event) => setRequestedUnits(event.target.value)} placeholder="0" type="number" value={requestedUnits} /></div><label>Observação<textarea onChange={(event) => setRequestNotes(event.target.value)} placeholder="Opcional" value={requestNotes} /></label>{requestFormError ? <p className="auth-error" role="alert">{requestFormError}</p> : null}<button className="primary-button full-width" disabled={isSubmittingRequest} type="submit">{isSubmittingRequest ? "Enviando..." : "Enviar solicitação"} <span>→</span></button></form></div> : null}
      {showProductForm ? <div className="modal-backdrop" role="presentation" onClick={() => setShowProductForm(false)}><form className="request-modal" role="dialog" aria-modal="true" aria-labelledby="product-title" onClick={(event) => event.stopPropagation()} onSubmit={handleCreateProduct}><button className="modal-close" onClick={() => setShowProductForm(false)} aria-label="Fechar" type="button">×</button><p className="eyebrow">CATÁLOGO</p><h2 id="product-title">Adicionar embalagem</h2><p className="modal-copy">Cadastre um produto para que a cozinha possa solicitá-lo.</p><label>SKU<input autoFocus maxLength={80} onChange={(event) => setProductSku(event.target.value)} placeholder="EMB-001" required value={productSku} /></label><label>Nome do produto<input maxLength={160} onChange={(event) => setProductName(event.target.value)} placeholder="Marmita 750 ml" required value={productName} /></label>{productFormError ? <p className="auth-error" role="alert">{productFormError}</p> : null}<button className="primary-button full-width" disabled={isSubmittingProduct} type="submit">{isSubmittingProduct ? "Salvando..." : "Salvar produto"} <span>→</span></button></form></div> : null}
      {showImportForm ? <ProductImportModal existingSkus={products.map((product) => product.sku)} onClose={() => setShowImportForm(false)} onImport={handleImportProducts} /> : null}
      {selectedRequisition ? <DecisionModal requisition={selectedRequisition} products={products} onClose={() => setSelectedRequisition(null)} onSaved={handleDecisionSaved} /> : null}
    </main>
  );
}
