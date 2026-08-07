"use client";

import { useEffect, useMemo, useState } from "react";

import {
  closeInventoryCount,
  getCurrentInventoryCount,
  openInventoryCount,
  updateInventoryCountItem,
} from "../../services/api-client";
import type { InventoryCountRead } from "../../types/inventory";

function currentMonthReference() {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-01`;
}

export default function InventoryCountPanel({ storeId }: { storeId: string }) {
  const [count, setCount] = useState<InventoryCountRead | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isOpening, setIsOpening] = useState(false);
  const [savingProduct, setSavingProduct] = useState<string | null>(null);
  const [isClosing, setIsClosing] = useState(false);

  useEffect(() => {
    let mounted = true;
    void getCurrentInventoryCount(storeId)
      .then((result) => {
        if (mounted) setCount(result);
      })
      .catch((cause) => {
        if (mounted) setError(cause instanceof Error ? cause.message : "Não foi possível carregar a contagem.");
      })
      .finally(() => {
        if (mounted) setIsLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, [storeId]);

  async function handleOpen() {
    setError(null);
    setIsOpening(true);
    try {
      setCount(await openInventoryCount(storeId, currentMonthReference()));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Não foi possível abrir a contagem.");
    } finally {
      setIsOpening(false);
    }
  }

  async function handleSave(productId: string, countedUnits: number) {
    if (!count || !Number.isInteger(countedUnits) || countedUnits < 0) return;
    setError(null);
    setSavingProduct(productId);
    try {
      setCount(await updateInventoryCountItem(count.id, productId, { counted_units: countedUnits, notes: null }));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Não foi possível salvar a contagem.");
    } finally {
      setSavingProduct(null);
    }
  }

  async function handleClose() {
    if (!count) return;
    setError(null);
    setIsClosing(true);
    try {
      setCount(await closeInventoryCount(count.id));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Não foi possível fechar a contagem.");
    } finally {
      setIsClosing(false);
    }
  }

  const countedItems = useMemo(() => count?.items.filter((item) => item.counted_at).length ?? 0, [count]);

  return (
    <section className="module-panel" aria-labelledby="inventory-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">ESTOQUE FÍSICO</p>
          <h2 id="inventory-title">Contagem mensal</h2>
          <p>Informe o saldo físico. Ao fechar, a diferença gera o ajuste de estoque automaticamente.</p>
        </div>
        {count?.status === "open" ? <button className="primary-button" disabled={isClosing || countedItems !== count.items.length} onClick={() => void handleClose()} type="button">{isClosing ? "Fechando..." : "Fechar contagem"} <span>→</span></button> : null}
      </div>
      {error ? <div className="integration-banner" role="alert">{error}</div> : null}
      {isLoading ? <div className="simple-card empty-state">Carregando contagem...</div> : null}
      {!isLoading && !count ? <div className="simple-card empty-state"><p>Nenhuma contagem aberta para este mês.</p><button className="secondary-button" disabled={isOpening} onClick={() => void handleOpen()} type="button">{isOpening ? "Abrindo..." : "Abrir contagem do mês"} <span>→</span></button></div> : null}
      {count ? <div className="simple-card count-card"><div className="count-summary"><strong>{count.reference_month.slice(0, 7)}</strong><span>{count.status === "open" ? `${countedItems}/${count.items.length} itens lançados` : "Contagem fechada e ajustada"}</span></div>{count.items.map((item) => <div className="count-row" key={item.product_id}><div><strong>{item.product_name}</strong><span>{item.product_sku} · saldo sistema: {item.current_stock_units} un.</span></div><input aria-label={`Contagem de ${item.product_name}`} disabled={count.status !== "open" || savingProduct === item.product_id} min="0" onChange={(event) => { const value = Number(event.target.value); setCount((current) => current ? { ...current, items: current.items.map((currentItem) => currentItem.product_id === item.product_id ? { ...currentItem, counted_units: value } : currentItem) } : current); }} onBlur={(event) => void handleSave(item.product_id, Number(event.target.value))} type="number" value={item.counted_units} /></div>)}</div> : null}
    </section>
  );
}
