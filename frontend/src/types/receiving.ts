export type PurchaseOrderItemRead = {
  id: string;
  product_id: string;
  product_name: string;
  product_sku: string;
  ordered_units: number;
  received_units: number;
  accepted_units: number;
  damaged_units: number;
  remaining_units: number;
};

export type PurchaseOrderRead = {
  id: string;
  store_id: string;
  supplier_id: string;
  supplier_name: string;
  status:
    | "awaiting_delivery"
    | "partially_received"
    | "overdue"
    | "received"
    | "closed_with_divergence";
  ordered_at: string | null;
  expected_delivery_date: string | null;
  notes: string | null;
  items: PurchaseOrderItemRead[];
};

export type ReceiptCreate = {
  purchase_order_id: string;
  notes: string | null;
  items: {
    purchase_order_item_id: string;
    received_units: number;
    accepted_units: number;
    damaged_units: number;
    notes: string | null;
  }[];
};

export type ReceiptRead = {
  id: string;
  purchase_order_id: string;
  received_by: string;
  received_at: string;
  notes: string | null;
  items: {
    id: string;
    purchase_order_item_id: string;
    received_units: number;
    accepted_units: number;
    damaged_units: number;
    notes: string | null;
  }[];
};
