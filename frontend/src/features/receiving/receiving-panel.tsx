"use client";

import { useEffect, useState } from "react";

import { listReceivingOrders, registerReceipt } from "../../services/api-client";
import type { PurchaseOrderRead } from "../../types/receiving";

type ReceiptDraft = Record<string, { received: number; accepted: number; damaged: number }>;

export default function ReceivingPanel({ storeId }: { storeId: string }) {
  const [orders, setOrders] = useState<PurchaseOrderRead[]>([]);
  const [selectedOrderId, setSelectedOrderId] = useState("");
  const [draft, setDraft] = useState<ReceiptDraft>({});
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    let mounted = true;
    void listReceivingOrders(storeId)
      .then((result) => {
        if (!mounted) return;
        setOrders(result);
        setSelectedOrderId(result[0]?.id ?? "");
      })
      .catch((cause) => {
        if (mounted) setError(cause instanceof Error ? cause.message : "Não foi possível carregar os pedidos.");
      })
      .finally(() => {
        if (mounted) setIsLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, [storeId]);

  const selectedOrder = orders.find((order) => order.id === selectedOrderId) ?? null;

  function setItemValue(itemId: string, field: "received" | "accepted" | "damaged", value: number) {
    setDraft((current) => ({
      ...current,
      [itemId]: { ...(current[itemId] ?? { received: 0, accepted: 0, damaged: 0 }), [field]: value },
    }));
  }

  async function handleRegister() {
    if (!selectedOrder) return;
    const items = selectedOrder.items.map((item) => {
      const values = draft[item.id] ?? { received: 0, accepted: 0, damaged: 0 };
      return {
        purchase_order_item_id: item.id,
        received_units: values.received,
        accepted_units: values.accepted,
        damaged_units: values.damaged,
        notes: null,
      };
    }).filter((item) => item.received_units > 0);
    setError(null);
    setIsSaving(true);
    try {
      await registerReceipt({ purchase_order_id: selectedOrder.id, notes: null, items });
      const result = await listReceivingOrders(storeId);
      setOrders(result);
      setSelectedOrderId(result[0]?.id ?? "");
      setDraft({});
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Não foi possível registrar o recebimento.");
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <section className="module-panel" aria-labelledby="receiving-title">
      <div className="section-heading"><div><p className="eyebrow">ENTRADA DE MERCADORIA</p><h2 id="receiving-title">Recebimento</h2><p>Confira as quantidades entregues e separe aceitas de avariadas antes de atualizar o estoque.</p></div></div>
      {error ? <div className="integration-banner" role="alert">{error}</div> : null}
      {isLoading ? <div className="simple-card empty-state">Carregando pedidos...</div> : null}
      {!isLoading && !orders.length ? <div className="simple-card empty-state">Não há pedidos aguardando recebimento.</div> : null}
      {orders.length ? <div className="receiving-layout"><div className="simple-card order-list"><h3>Pedidos aguardando</h3>{orders.map((order) => <button className={`order-select ${selectedOrderId === order.id ? "selected" : ""}`} key={order.id} onClick={() => { setSelectedOrderId(order.id); setDraft({}); }} type="button"><strong>{order.supplier_name}</strong><span>{order.items.length} itens · {order.expected_delivery_date ?? "sem previsão"}</span></button>)}</div>{selectedOrder ? <div className="simple-card receiving-form"><div className="section-heading compact"><div><h3>Conferir {selectedOrder.supplier_name}</h3><p>Pedido {selectedOrder.id.slice(0, 8)}</p></div><button className="primary-button" disabled={isSaving} onClick={() => void handleRegister()} type="button">{isSaving ? "Salvando..." : "Registrar recebimento"}</button></div>{selectedOrder.items.map((item) => { const values = draft[item.id] ?? { received: 0, accepted: 0, damaged: 0 }; return <div className="receiving-row" key={item.id}><div><strong>{item.product_name}</strong><span>{item.product_sku} · pedido: {item.ordered_units} · restante: {item.remaining_units}</span></div><label>Recebidas<input min="0" max={item.remaining_units} onChange={(event) => setItemValue(item.id, "received", Number(event.target.value))} type="number" value={values.received} /></label><label>Aceitas<input min="0" onChange={(event) => setItemValue(item.id, "accepted", Number(event.target.value))} type="number" value={values.accepted} /></label><label>Avariadas<input min="0" onChange={(event) => setItemValue(item.id, "damaged", Number(event.target.value))} type="number" value={values.damaged} /></label></div>; })}</div> : null}</div> : null}
    </section>
  );
}
