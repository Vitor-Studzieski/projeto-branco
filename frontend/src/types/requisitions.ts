export type RequisitionPriority = "normal" | "urgent";

export type RequisitionStatus =
  | "draft"
  | "sent"
  | "under_review"
  | "approved"
  | "partially_approved"
  | "rejected"
  | "converted_to_order"
  | "fulfilled"
  | "cancelled";

export type RequisitionItemCreate = {
  product_id: string;
  requested_units: number;
  notes?: string | null;
};

export type RequisitionCreate = {
  store_id: string;
  priority: RequisitionPriority;
  notes?: string | null;
  items: RequisitionItemCreate[];
};

export type RequisitionItemRead = {
  id: string;
  product_id: string;
  requested_units: number;
  notes: string | null;
  product_name?: string | null;
  product_sku?: string | null;
};

export type RequisitionRead = {
  id: string;
  store_id: string;
  created_by: string;
  status: RequisitionStatus;
  priority: RequisitionPriority;
  notes: string | null;
  sent_at: string | null;
  decided_at: string | null;
  created_at: string;
  updated_at: string;
  items: RequisitionItemRead[];
};

export type ManagerDecisionItemCreate = {
  requisition_item_id: string;
  approved_units: number;
  rejection_reason?: string | null;
};

export type ManagerDecisionCreate = {
  justification?: string | null;
  items: ManagerDecisionItemCreate[];
};

export type BootstrapFirstManager = {
  name: string;
  email: string;
  password: string;
  store_name: string;
  setup_token: string;
};

export type BootstrapResult = {
  user_id: string;
  store_id: string;
  email: string;
  store_name: string;
  message: string;
};
