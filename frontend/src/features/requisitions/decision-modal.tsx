"use client";

import { FormEvent, useState } from "react";

import { decideRequisition } from "../../services/api-client";
import type { ProductRead } from "../../types/catalog";
import type {
  ManagerDecisionItemCreate,
  RequisitionRead,
} from "../../types/requisitions";

type DecisionModalProps = {
  requisition: RequisitionRead;
  products: ProductRead[];
  onClose: () => void;
  onSaved: (requisition: RequisitionRead) => void;
};

function initialQuantities(requisition: RequisitionRead): Record<string, string> {
  return Object.fromEntries(
    requisition.items.map((item) => [item.id, String(item.requested_units)]),
  );
}

export default function DecisionModal({
  requisition,
  products,
  onClose,
  onSaved,
}: DecisionModalProps) {
  const [approvedUnits, setApprovedUnits] = useState(() => initialQuantities(requisition));
  const [rejectionReasons, setRejectionReasons] = useState<Record<string, string>>({});
  const [justification, setJustification] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const productNames = new Map(products.map((product) => [product.id, product.name]));

  function setAllQuantities(value: (requestedUnits: number) => number) {
    setApprovedUnits(
      Object.fromEntries(
        requisition.items.map((item) => [item.id, String(value(item.requested_units))]),
      ),
    );
  }

  function rejectAll() {
    setAllQuantities(() => 0);
    setRejectionReasons(
      Object.fromEntries(
        requisition.items.map((item) => [item.id, "Não aprovado neste momento."]),
      ),
    );
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    let items: ManagerDecisionItemCreate[];
    try {
      items = requisition.items.map((item) => {
        const value = Number(approvedUnits[item.id]);
        const reason = rejectionReasons[item.id]?.trim() || null;
        if (!Number.isInteger(value) || value < 0 || value > item.requested_units) {
          throw new Error(`Informe uma quantidade válida para ${item.product_name ?? item.product_id}.`);
        }
        if (value === 0 && !reason) {
          throw new Error(`Informe o motivo da rejeição de ${item.product_name ?? item.product_id}.`);
        }
        return {
          requisition_item_id: item.id,
          approved_units: value,
          rejection_reason: reason,
        };
      });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Verifique os itens da decisão.");
      return;
    }

    setIsSubmitting(true);
    try {
      const updated = await decideRequisition(requisition.id, {
        justification: justification.trim() || null,
        items,
      });
      onSaved(updated);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Não foi possível registrar a decisão.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <form
        className="request-modal decision-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="decision-title"
        onClick={(event) => event.stopPropagation()}
        onSubmit={handleSubmit}
      >
        <button className="modal-close" onClick={onClose} aria-label="Fechar" type="button">×</button>
        <p className="eyebrow">ANÁLISE DO GESTOR</p>
        <h2 id="decision-title">Decidir solicitação</h2>
        <p className="modal-copy">Aprovação parcial é permitida. Zero unidades exige justificativa por item.</p>

        <div className="decision-actions">
          <button className="secondary-button" onClick={() => setAllQuantities((units) => units)} type="button">Aprovar tudo</button>
          <button className="secondary-button" onClick={rejectAll} type="button">Rejeitar tudo</button>
        </div>

        <div className="decision-list">
          {requisition.items.map((item) => {
            const productName = productNames.get(item.product_id) ?? item.product_name ?? "Produto do catálogo";
            const units = Number(approvedUnits[item.id]);
            return (
              <div className="decision-item" key={item.id}>
                <div>
                  <strong>{productName}</strong>
                  <span>Solicitado: {item.requested_units.toLocaleString("pt-BR")} un.</span>
                </div>
                <label>
                  Aprovar
                  <input
                    aria-label={`Quantidade aprovada de ${productName}`}
                    min="0"
                    max={item.requested_units}
                    onChange={(event) => setApprovedUnits((current) => ({ ...current, [item.id]: event.target.value }))}
                    type="number"
                    value={approvedUnits[item.id] ?? "0"}
                  />
                </label>
                {units === 0 ? <input className="decision-reason" aria-label={`Motivo da rejeição de ${productName}`} onChange={(event) => setRejectionReasons((current) => ({ ...current, [item.id]: event.target.value }))} placeholder="Motivo da rejeição" value={rejectionReasons[item.id] ?? ""} /> : null}
              </div>
            );
          })}
        </div>

        <label>
          Justificativa geral
          <textarea onChange={(event) => setJustification(event.target.value)} placeholder="Opcional" value={justification} />
        </label>
        {error ? <p className="auth-error" role="alert">{error}</p> : null}
        <button className="primary-button full-width" disabled={isSubmitting} type="submit">
          {isSubmitting ? "Salvando..." : "Registrar decisão"} <span>→</span>
        </button>
      </form>
    </div>
  );
}
