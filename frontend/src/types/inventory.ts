export type InventoryCountItemRead = {
  id: string;
  inventory_count_id: string;
  product_id: string;
  product_name: string;
  product_sku: string;
  current_stock_units: number;
  counted_units: number;
  counted_at: string | null;
  notes: string | null;
};

export type InventoryCountRead = {
  id: string;
  store_id: string;
  reference_month: string;
  status: "open" | "closed" | "needs_review";
  opened_at: string;
  closed_at: string | null;
  created_by: string;
  items: InventoryCountItemRead[];
};
