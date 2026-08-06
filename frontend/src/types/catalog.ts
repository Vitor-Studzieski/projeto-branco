export type UserRole = "kitchen" | "manager" | "receiving";

export type ProductCreate = {
  store_id: string;
  sku: string;
  name: string;
  reorder_lead_time_days?: number;
  safety_coverage_days?: number;
};

export type ProductRead = ProductCreate & {
  id: string;
  active: boolean;
  reorder_lead_time_days: number;
  safety_coverage_days: number;
  created_at: string;
  updated_at: string;
};
