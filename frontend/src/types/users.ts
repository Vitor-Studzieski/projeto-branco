export type UserRole = "kitchen" | "manager" | "receiving";

export type UserRead = {
  id: string;
  store_id: string;
  email: string;
  name: string;
  active: boolean;
  must_change_profile: boolean;
  role: UserRole;
  created_at: string;
  updated_at: string;
};

export type UserCreate = {
  store_id: string;
  name: string;
  email: string;
  password: string;
  role: UserRole;
};

export type UserUpdate = {
  name?: string;
  active?: boolean;
  role?: UserRole;
};
