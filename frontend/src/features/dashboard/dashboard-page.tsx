"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { createClient as createSupabaseClient } from "../../integrations/supabase/client";
import { createRequisition, listRequisitions } from "../../services/api-client";
import {
  getCurrentProfile,
  getCurrentStore,
  listActiveProducts,
  type CatalogProduct,
} from "../../services/catalog-service";
import type { RequisitionRead, RequisitionStatus } from "../../types/requisitions";

type RequestStatus = "Em análise" | "Aprovado" | "Recebido" | "Recusado" | "Rascunho";

const requests: Array<{
  product: string;
  quantity: string;
  date: string;
  status: RequestStatus;
  tone: string;
}> = [
  { product: "Marmita 750 ml", quantity: "500 un.", date: "Hoje, 08:42", status: "Em análise", tone: "warning" },
  { product: "Tampa para marmita 750 ml", quantity: "500 un.", date: "Hoje, 08:42", status: "Em análise", tone: "warning" },
  { product: "Pote molho 100 ml", quantity: "300 un.", date: "02 ago, 16:20", status: "Aprovado", tone: "success" },
  { product: "Saco kraft P", quantity: "1.000 un.", date: "30 jul, 09:14", status: "Recebido", tone: "neutral" },
];

const navigation = [
  { label: "Visão geral", icon: "⌂" },
  { label: "Solicitações", icon: "▣", count: 3 },
  { label: "Estoque", icon: "◫" },
  { label: "Contagem mensal", icon: "✓" },
  { label: "Pedidos", icon: "↗" },
];

type DashboardRequest = (typeof requests)[number];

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
  products: CatalogProduct[],
): DashboardRequest[] {
  const productNames = new Map(products.map((product) => [product.id, product.name]));
  const presentation = statusPresentation(requisition.status);

  return requisition.items.map((item) => ({
    product: productNames.get(item.product_id) ?? "Produto do catálogo",
    quantity: `${new Intl.NumberFormat("pt-BR").format(item.requested_units)} un.`,
    date: formatRequestDate(requisition.created_at),
    ...presentation,
  }));
}

export default function Home() {
  const router = useRouter();
  const [active, setActive] = useState("Visão geral");
  const [showRequest, setShowRequest] = useState(false);
  const [displayName, setDisplayName] = useState("Mariana Alves");
  const [storeName, setStoreName] = useState("Loja 1");
  const [storeId, setStoreId] = useState<string | null>(null);
  const [products, setProducts] = useState<CatalogProduct[]>([]);
  const [recentRequests, setRecentRequests] = useState<DashboardRequest[]>(requests);
  const [authError, setAuthError] = useState<string | null>(null);
  const [selectedProductId, setSelectedProductId] = useState("");
  const [requestedUnits, setRequestedUnits] = useState("");
  const [requestNotes, setRequestNotes] = useState("");
  const [requestFormError, setRequestFormError] = useState<string | null>(null);
  const [isSubmittingRequest, setIsSubmittingRequest] = useState(false);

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

      try {
        const [store, profile] = await Promise.all([getCurrentStore(), getCurrentProfile()]);
        if (!isMounted) return;

        if (!store) {
          setAuthError("Sua conta ainda não foi vinculada a uma loja. Fale com o gestor.");
          return;
        }

        setStoreId(store.id);
        setStoreName(store.name);
        setDisplayName(profile?.name ?? user.email?.split("@")[0] ?? "Usuário");

        const [catalog, serverRequests] = await Promise.all([
          listActiveProducts(store.id),
          listRequisitions(store.id),
        ]);
        if (!isMounted) return;

        setProducts(catalog);
        setSelectedProductId((current) => current || catalog[0]?.id || "");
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
      setRecentRequests((current) => [
        ...mapRequisitionToRows(created, products),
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
          <span>{storeName} · Cozinha</span>
          <span className="chevron">⌄</span>
        </div>

        <nav className="main-nav" aria-label="Navegação principal">
          <span className="nav-label">Menu principal</span>
          {navigation.map((item) => (
            <button
              className={`nav-item ${active === item.label ? "active" : ""}`}
              key={item.label}
              onClick={() => setActive(item.label)}
              type="button"
            >
              <span className="nav-icon" aria-hidden="true">{item.icon}</span>
              <span>{item.label}</span>
              {item.count ? <span className="nav-count">{item.count}</span> : null}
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
            <div className="avatar">MA</div>
            <div className="user-details">
              <strong>{displayName}</strong>
              <span>Responsável pela cozinha</span>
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
            <button className="primary-button" onClick={() => setShowRequest(true)} type="button">
              <span>＋</span> Fazer solicitação
            </button>
          </div>

          {authError ? <div className="integration-banner" role="status">{authError}</div> : null}

          <div className="notice-banner">
            <div className="notice-symbol">!</div>
            <div><strong>Contagem mensal pendente</strong><span>A contagem de agosto deve ser concluída até 05 de agosto.</span></div>
            <button type="button" onClick={() => setActive("Contagem mensal")}>Fazer agora <span>→</span></button>
          </div>

          <div className="stats-grid">
            <article className="stat-card">
              <div className="stat-top"><span>Solicitações abertas</span><span className="stat-icon blue">▣</span></div>
              <div className="stat-value">3</div>
              <div className="stat-caption"><span className="trend up">↑ 2</span> desde ontem</div>
            </article>
            <article className="stat-card">
              <div className="stat-top"><span>Itens em estoque</span><span className="stat-icon green">◫</span></div>
              <div className="stat-value">12.480</div>
              <div className="stat-caption"><span className="trend neutral-trend">→</span> última contagem: 01 ago</div>
            </article>
            <article className="stat-card">
              <div className="stat-top"><span>Itens em atenção</span><span className="stat-icon orange">!</span></div>
              <div className="stat-value">2</div>
              <div className="stat-caption"><span className="trend down">↓ 1</span> desde ontem</div>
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
                <button className="row-action" aria-label={`Abrir solicitação de ${request.product}`} type="button">···</button>
              </div>
            ))}
          </div>

          <div className="bottom-grid">
            <article className="simple-card stock-card">
              <div className="section-heading compact"><div><h2>Estoque em atenção</h2><p>Produtos que merecem acompanhamento.</p></div><button className="text-button" type="button">Ver estoque <span>→</span></button></div>
              <div className="attention-item"><span className="product-thumb warning-thumb">▥</span><div><strong>Marmita 500 ml</strong><span>Restam 180 unidades</span></div><span className="low-badge">Baixo</span></div>
              <div className="attention-item"><span className="product-thumb warning-thumb">▥</span><div><strong>Pote molho 100 ml</strong><span>Restam 240 unidades</span></div><span className="low-badge">Baixo</span></div>
            </article>
            <article className="simple-card quick-card">
              <div className="quick-icon">✦</div><div><h2>Próximo passo</h2><p>Complete a contagem mensal para atualizar suas recomendações de compra.</p><button className="secondary-button" onClick={() => setActive("Contagem mensal")} type="button">Abrir contagem <span>→</span></button></div>
            </article>
          </div>
        </div>
      </section>

      {showRequest ? <div className="modal-backdrop" role="presentation" onClick={() => setShowRequest(false)}><form className="request-modal" role="dialog" aria-modal="true" aria-labelledby="request-title" onClick={(event) => event.stopPropagation()} onSubmit={handleCreateRequest}><button className="modal-close" onClick={() => setShowRequest(false)} aria-label="Fechar" type="button">×</button><p className="eyebrow">NOVA SOLICITAÇÃO</p><h2 id="request-title">O que a cozinha precisa?</h2><p className="modal-copy">Selecione uma embalagem e informe a quantidade desejada.</p><label>Produto<select autoFocus onChange={(event) => setSelectedProductId(event.target.value)} value={selectedProductId}><option value="">Selecione um produto</option>{products.map((product) => <option key={product.id} value={product.id}>{product.name} · {product.sku}</option>)}</select></label><div className="modal-product"><span className="product-thumb">▥</span><div><strong>{products.find((product) => product.id === selectedProductId)?.name ?? "Nenhum produto selecionado"}</strong><span>{products.length ? "Disponível no catálogo" : "Cadastre produtos para começar"}</span></div><input className="quantity-input" aria-label="Quantidade" min="1" onChange={(event) => setRequestedUnits(event.target.value)} placeholder="0" type="number" value={requestedUnits} /></div><label>Observação<textarea onChange={(event) => setRequestNotes(event.target.value)} placeholder="Opcional" value={requestNotes} /></label>{requestFormError ? <p className="auth-error" role="alert">{requestFormError}</p> : null}<button className="primary-button full-width" disabled={isSubmittingRequest} type="submit">{isSubmittingRequest ? "Enviando..." : "Enviar solicitação"} <span>→</span></button></form></div> : null}
    </main>
  );
}
