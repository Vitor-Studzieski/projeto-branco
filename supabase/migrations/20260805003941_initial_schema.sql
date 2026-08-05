-- Controle de Embalagens — schema inicial do MVP
--
-- Esta migration é a fonte versionada do banco. Ela foi desenhada para o
-- Supabase/PostgreSQL e mantém a service_role exclusivamente no backend.

create extension if not exists pgcrypto;

create schema if not exists private;
revoke all on schema private from public, anon, authenticated;

create type public.requisition_status as enum (
  'draft',
  'sent',
  'under_review',
  'approved',
  'partially_approved',
  'rejected',
  'converted_to_order',
  'fulfilled',
  'cancelled'
);

create type public.requisition_priority as enum ('normal', 'urgent');

create type public.inventory_count_status as enum (
  'open',
  'closed',
  'needs_review'
);

create type public.inventory_movement_type as enum (
  'receipt',
  'count_adjustment',
  'manual_adjustment',
  'consumption'
);

create type public.inventory_movement_source_type as enum (
  'receipt',
  'inventory_count',
  'manual_adjustment',
  'consumption_record'
);

create type public.purchase_order_status as enum (
  'draft',
  'ordered',
  'awaiting_delivery',
  'partially_received',
  'received',
  'overdue',
  'closed_with_divergence',
  'cancelled'
);

create type public.consumption_status as enum (
  'calculated',
  'needs_review',
  'resolved'
);

create type public.recommendation_status as enum ('available', 'blocked');

create type public.manager_decision_status as enum (
  'approved',
  'partially_approved',
  'rejected'
);

create or replace function private.set_updated_at()
returns trigger
language plpgsql
set search_path = pg_catalog
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create table public.stores (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  timezone text not null default 'America/Sao_Paulo',
  active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.roles (
  id uuid primary key default gen_random_uuid(),
  slug text not null unique,
  name text not null,
  created_at timestamptz not null default now(),
  constraint roles_slug_check check (slug in ('kitchen', 'manager', 'receiving'))
);

create table public.users (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null unique,
  name text not null,
  active boolean not null default true,
  must_change_profile boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.user_store_roles (
  user_id uuid not null references public.users(id) on delete cascade,
  store_id uuid not null references public.stores(id) on delete cascade,
  role_id uuid not null references public.roles(id) on delete restrict,
  created_at timestamptz not null default now(),
  primary key (user_id, store_id, role_id)
);

create table public.suppliers (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  contact_name text,
  contact_email text,
  contact_phone text,
  active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.products (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  sku text not null,
  name text not null,
  active boolean not null default true,
  reorder_lead_time_days integer not null default 15,
  safety_coverage_days integer not null default 7,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (store_id, sku),
  constraint products_reorder_lead_time_check check (reorder_lead_time_days >= 0),
  constraint products_safety_coverage_check check (safety_coverage_days >= 0)
);

create table public.product_package_options (
  id uuid primary key default gen_random_uuid(),
  product_id uuid not null references public.products(id) on delete cascade,
  supplier_id uuid not null references public.suppliers(id) on delete restrict,
  label text not null,
  units_per_package integer not null,
  package_price numeric(12, 2) not null default 0,
  min_packages integer not null default 1,
  active boolean not null default true,
  valid_from date not null default current_date,
  valid_to date,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint package_options_units_check check (units_per_package > 0),
  constraint package_options_price_check check (package_price >= 0),
  constraint package_options_min_packages_check check (min_packages >= 1),
  constraint package_options_validity_check check (valid_to is null or valid_to >= valid_from)
);

create table public.requisitions (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  created_by uuid not null references public.users(id) on delete restrict,
  status public.requisition_status not null default 'draft',
  priority public.requisition_priority not null default 'normal',
  notes text,
  previous_requisition_id uuid references public.requisitions(id) on delete set null,
  sent_at timestamptz,
  decided_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.requisition_items (
  id uuid primary key default gen_random_uuid(),
  requisition_id uuid not null references public.requisitions(id) on delete cascade,
  product_id uuid not null references public.products(id) on delete restrict,
  requested_units integer not null,
  notes text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (requisition_id, product_id),
  constraint requisition_items_requested_units_check check (requested_units > 0)
);

create table public.inventory_counts (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  reference_month date not null,
  status public.inventory_count_status not null default 'open',
  opened_at timestamptz not null default now(),
  closed_at timestamptz,
  created_by uuid not null references public.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (store_id, reference_month),
  constraint inventory_counts_month_check check (reference_month = date_trunc('month', reference_month)::date),
  constraint inventory_counts_dates_check check (closed_at is null or closed_at >= opened_at)
);

create table public.inventory_count_items (
  id uuid primary key default gen_random_uuid(),
  inventory_count_id uuid not null references public.inventory_counts(id) on delete cascade,
  product_id uuid not null references public.products(id) on delete restrict,
  counted_units integer not null,
  notes text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (inventory_count_id, product_id),
  constraint inventory_count_items_counted_units_check check (counted_units >= 0)
);

create table public.inventory_movements (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  product_id uuid not null references public.products(id) on delete restrict,
  occurred_at timestamptz not null default now(),
  quantity_delta integer not null,
  movement_type public.inventory_movement_type not null,
  source_type public.inventory_movement_source_type not null,
  source_id uuid not null,
  created_by uuid not null references public.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  constraint inventory_movements_delta_check check (quantity_delta <> 0),
  unique (source_type, source_id, product_id, movement_type)
);

create table public.purchase_orders (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  supplier_id uuid not null references public.suppliers(id) on delete restrict,
  status public.purchase_order_status not null default 'draft',
  ordered_at timestamptz,
  expected_delivery_date date,
  notes text,
  created_by uuid not null references public.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint purchase_orders_dates_check check (
    expected_delivery_date is null or ordered_at is null or expected_delivery_date >= ordered_at::date
  )
);

create table public.purchase_order_items (
  id uuid primary key default gen_random_uuid(),
  purchase_order_id uuid not null references public.purchase_orders(id) on delete cascade,
  product_id uuid not null references public.products(id) on delete restrict,
  package_option_id uuid not null references public.product_package_options(id) on delete restrict,
  ordered_packages integer not null,
  ordered_units integer not null,
  unit_price_snapshot numeric(12, 2) not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (purchase_order_id, product_id, package_option_id),
  constraint purchase_order_items_packages_check check (ordered_packages > 0),
  constraint purchase_order_items_units_check check (ordered_units > 0),
  constraint purchase_order_items_price_check check (unit_price_snapshot >= 0)
);

create table public.manager_decisions (
  id uuid primary key default gen_random_uuid(),
  requisition_id uuid not null unique references public.requisitions(id) on delete restrict,
  decided_by uuid not null references public.users(id) on delete restrict,
  status public.manager_decision_status not null,
  justification text,
  created_at timestamptz not null default now()
);

create table public.manager_decision_items (
  id uuid primary key default gen_random_uuid(),
  manager_decision_id uuid not null references public.manager_decisions(id) on delete cascade,
  requisition_item_id uuid not null references public.requisition_items(id) on delete restrict,
  suggested_units integer not null,
  approved_units integer not null default 0,
  rejection_reason text,
  created_at timestamptz not null default now(),
  unique (manager_decision_id, requisition_item_id),
  constraint manager_decision_items_suggested_check check (suggested_units >= 0),
  constraint manager_decision_items_approved_check check (approved_units >= 0),
  constraint manager_decision_items_approved_limit_check check (approved_units <= suggested_units)
);

create table public.purchase_order_item_sources (
  id uuid primary key default gen_random_uuid(),
  purchase_order_item_id uuid not null references public.purchase_order_items(id) on delete cascade,
  requisition_item_id uuid references public.requisition_items(id) on delete restrict,
  manager_decision_item_id uuid references public.manager_decision_items(id) on delete restrict,
  created_at timestamptz not null default now(),
  constraint purchase_order_item_sources_one_origin_check check (
    (requisition_item_id is not null)::integer + (manager_decision_item_id is not null)::integer = 1
  ),
  unique (purchase_order_item_id, requisition_item_id),
  unique (purchase_order_item_id, manager_decision_item_id)
);

create table public.receipts (
  id uuid primary key default gen_random_uuid(),
  purchase_order_id uuid not null references public.purchase_orders(id) on delete restrict,
  received_by uuid not null references public.users(id) on delete restrict,
  received_at timestamptz not null default now(),
  notes text,
  created_at timestamptz not null default now()
);

create table public.receipt_items (
  id uuid primary key default gen_random_uuid(),
  receipt_id uuid not null references public.receipts(id) on delete cascade,
  purchase_order_item_id uuid not null references public.purchase_order_items(id) on delete restrict,
  received_units integer not null,
  accepted_units integer not null,
  damaged_units integer not null default 0,
  notes text,
  created_at timestamptz not null default now(),
  unique (receipt_id, purchase_order_item_id),
  constraint receipt_items_received_check check (received_units >= 0),
  constraint receipt_items_accepted_check check (accepted_units >= 0),
  constraint receipt_items_damaged_check check (damaged_units >= 0),
  constraint receipt_items_totals_check check (accepted_units + damaged_units <= received_units)
);

create table public.consumption_records (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  product_id uuid not null references public.products(id) on delete restrict,
  period_start date not null,
  period_end date not null,
  consumed_units integer not null,
  status public.consumption_status not null default 'calculated',
  justification text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (store_id, product_id, period_start, period_end),
  constraint consumption_records_period_check check (period_end >= period_start),
  constraint consumption_records_units_check check (consumed_units >= 0)
);

create table public.demand_forecasts (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  product_id uuid not null references public.products(id) on delete restrict,
  forecast_month date not null,
  predicted_units numeric(12, 2) not null,
  method_version text not null,
  source_consumption_count integer not null default 0,
  created_at timestamptz not null default now(),
  unique (store_id, product_id, forecast_month, method_version),
  constraint demand_forecasts_month_check check (forecast_month = date_trunc('month', forecast_month)::date),
  constraint demand_forecasts_units_check check (predicted_units >= 0),
  constraint demand_forecasts_source_count_check check (source_consumption_count >= 0)
);

create table public.purchase_recommendations (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  product_id uuid not null references public.products(id) on delete restrict,
  forecast_id uuid references public.demand_forecasts(id) on delete set null,
  current_stock_units integer not null default 0,
  pending_inbound_units integer not null default 0,
  safety_stock_units integer not null default 0,
  required_units integer not null default 0,
  recommended_packages integer not null default 0,
  recommended_units integer not null default 0,
  estimated_cost numeric(12, 2) not null default 0,
  status public.recommendation_status not null default 'available',
  block_reason text,
  method_version text not null,
  created_at timestamptz not null default now(),
  constraint purchase_recommendations_stock_check check (current_stock_units >= 0),
  constraint purchase_recommendations_inbound_check check (pending_inbound_units >= 0),
  constraint purchase_recommendations_safety_check check (safety_stock_units >= 0),
  constraint purchase_recommendations_required_check check (required_units >= 0),
  constraint purchase_recommendations_packages_check check (recommended_packages >= 0),
  constraint purchase_recommendations_units_check check (recommended_units >= 0),
  constraint purchase_recommendations_cost_check check (estimated_cost >= 0)
);

create table public.audit_logs (
  id uuid primary key default gen_random_uuid(),
  actor_id uuid references public.users(id) on delete set null,
  store_id uuid references public.stores(id) on delete set null,
  action text not null,
  entity_type text not null,
  entity_id uuid,
  before_data jsonb,
  after_data jsonb,
  request_id text,
  created_at timestamptz not null default now()
);

create table public.notifications (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  store_id uuid references public.stores(id) on delete set null,
  notification_type text not null,
  title text not null,
  body text not null,
  read_at timestamptz,
  created_at timestamptz not null default now()
);

create table public.idempotency_keys (
  id uuid primary key default gen_random_uuid(),
  key text not null,
  user_id uuid not null references public.users(id) on delete cascade,
  route text not null,
  request_hash text not null,
  response_status smallint,
  response_body jsonb,
  expires_at timestamptz not null,
  created_at timestamptz not null default now(),
  unique (key, user_id, route),
  constraint idempotency_keys_key_check check (char_length(key) between 1 and 255),
  constraint idempotency_keys_status_check check (response_status is null or response_status between 100 and 599)
);

create or replace function public.create_requisition(
  p_store_id uuid,
  p_created_by uuid,
  p_priority public.requisition_priority default 'normal',
  p_notes text default null,
  p_items jsonb default '[]'::jsonb
)
returns public.requisitions
language plpgsql
set search_path = public, pg_catalog
as $$
declare
  created_requisition public.requisitions;
  item jsonb;
  item_product_id uuid;
  item_requested_units integer;
begin
  if jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 then
    raise exception using
      errcode = '22023',
      message = 'A solicitação precisa ter pelo menos um item.';
  end if;

  if not exists (
    select 1
    from public.user_store_roles usr
    where usr.user_id = p_created_by
      and usr.store_id = p_store_id
  ) then
    raise exception using
      errcode = '42501',
      message = 'O usuário não possui acesso à loja informada.';
  end if;

  if exists (
    select item->>'product_id'
    from jsonb_array_elements(p_items) as items(item)
    group by item->>'product_id'
    having count(*) > 1
  ) then
    raise exception using
      errcode = '22023',
      message = 'Um produto não pode aparecer mais de uma vez na solicitação.';
  end if;

  insert into public.requisitions (store_id, created_by, priority, notes)
  values (p_store_id, p_created_by, p_priority, nullif(trim(p_notes), ''))
  returning * into created_requisition;

  for item in select value from jsonb_array_elements(p_items)
  loop
    begin
      item_product_id := (item->>'product_id')::uuid;
      item_requested_units := (item->>'requested_units')::integer;
    exception when invalid_text_representation then
      raise exception using
        errcode = '22023',
        message = 'Produto ou quantidade inválida na solicitação.';
    end;

    if item_requested_units is null or item_requested_units <= 0 then
      raise exception using
        errcode = '22023',
        message = 'A quantidade solicitada deve ser maior que zero.';
    end if;

    if not exists (
      select 1
      from public.products p
      where p.id = item_product_id
        and p.store_id = p_store_id
        and p.active = true
    ) then
      raise exception using
        errcode = '22023',
        message = 'O produto não existe ou não está ativo na loja.';
    end if;

    insert into public.requisition_items (
      requisition_id,
      product_id,
      requested_units,
      notes
    )
    values (
      created_requisition.id,
      item_product_id,
      item_requested_units,
      nullif(trim(item->>'notes'), '')
    );
  end loop;

  return created_requisition;
end;
$$;

revoke all on function public.create_requisition(
  uuid,
  uuid,
  public.requisition_priority,
  text,
  jsonb
) from public, anon, authenticated;
grant execute on function public.create_requisition(
  uuid,
  uuid,
  public.requisition_priority,
  text,
  jsonb
) to service_role;

create index products_store_active_idx on public.products (store_id, active);
create index package_options_product_active_idx on public.product_package_options (product_id, active);
create index user_store_roles_store_idx on public.user_store_roles (store_id, user_id);
create index requisitions_store_status_created_idx on public.requisitions (store_id, status, created_at desc);
create index requisition_items_product_idx on public.requisition_items (product_id);
create index inventory_counts_store_month_idx on public.inventory_counts (store_id, reference_month desc);
create index inventory_count_items_product_idx on public.inventory_count_items (product_id);
create index inventory_movements_balance_idx on public.inventory_movements (store_id, product_id, occurred_at desc);
create index purchase_orders_store_status_idx on public.purchase_orders (store_id, status, created_at desc);
create index purchase_order_items_product_idx on public.purchase_order_items (product_id);
create index manager_decisions_requisition_idx on public.manager_decisions (requisition_id);
create index receipts_purchase_order_idx on public.receipts (purchase_order_id, received_at desc);
create index consumption_records_product_period_idx on public.consumption_records (store_id, product_id, period_end desc);
create index demand_forecasts_lookup_idx on public.demand_forecasts (store_id, product_id, forecast_month desc);
create index purchase_recommendations_lookup_idx on public.purchase_recommendations (store_id, product_id, created_at desc);
create index audit_logs_entity_idx on public.audit_logs (entity_type, entity_id, created_at desc);
create index audit_logs_store_created_idx on public.audit_logs (store_id, created_at desc);
create index notifications_user_unread_idx on public.notifications (user_id, read_at, created_at desc);
create index idempotency_keys_expiration_idx on public.idempotency_keys (expires_at);

create trigger stores_set_updated_at
before update on public.stores
for each row execute function private.set_updated_at();

create trigger users_set_updated_at
before update on public.users
for each row execute function private.set_updated_at();

create trigger suppliers_set_updated_at
before update on public.suppliers
for each row execute function private.set_updated_at();

create trigger products_set_updated_at
before update on public.products
for each row execute function private.set_updated_at();

create trigger package_options_set_updated_at
before update on public.product_package_options
for each row execute function private.set_updated_at();

create trigger requisitions_set_updated_at
before update on public.requisitions
for each row execute function private.set_updated_at();

create trigger requisition_items_set_updated_at
before update on public.requisition_items
for each row execute function private.set_updated_at();

create trigger inventory_counts_set_updated_at
before update on public.inventory_counts
for each row execute function private.set_updated_at();

create trigger inventory_count_items_set_updated_at
before update on public.inventory_count_items
for each row execute function private.set_updated_at();

create trigger purchase_orders_set_updated_at
before update on public.purchase_orders
for each row execute function private.set_updated_at();

create trigger purchase_order_items_set_updated_at
before update on public.purchase_order_items
for each row execute function private.set_updated_at();

create trigger consumption_records_set_updated_at
before update on public.consumption_records
for each row execute function private.set_updated_at();

insert into public.roles (slug, name)
values
  ('kitchen', 'Cozinha'),
  ('manager', 'Gerente'),
  ('receiving', 'Recebimento')
on conflict (slug) do nothing;

alter table public.stores enable row level security;
alter table public.roles enable row level security;
alter table public.users enable row level security;
alter table public.user_store_roles enable row level security;
alter table public.suppliers enable row level security;
alter table public.products enable row level security;
alter table public.product_package_options enable row level security;
alter table public.requisitions enable row level security;
alter table public.requisition_items enable row level security;
alter table public.inventory_counts enable row level security;
alter table public.inventory_count_items enable row level security;
alter table public.inventory_movements enable row level security;
alter table public.purchase_orders enable row level security;
alter table public.purchase_order_items enable row level security;
alter table public.manager_decisions enable row level security;
alter table public.manager_decision_items enable row level security;
alter table public.purchase_order_item_sources enable row level security;
alter table public.receipts enable row level security;
alter table public.receipt_items enable row level security;
alter table public.consumption_records enable row level security;
alter table public.demand_forecasts enable row level security;
alter table public.purchase_recommendations enable row level security;
alter table public.audit_logs enable row level security;
alter table public.notifications enable row level security;
alter table public.idempotency_keys enable row level security;

revoke all on all tables in schema public from anon;
revoke all on all tables in schema public from authenticated;
grant usage on schema public to authenticated;
grant all on all tables in schema public to service_role;

grant select on public.roles to authenticated;
grant select on public.users to authenticated;
grant select on public.user_store_roles to authenticated;
grant select on public.stores to authenticated;
grant select on public.suppliers to authenticated;
grant select on public.products to authenticated;
grant select on public.product_package_options to authenticated;
grant select, insert, update on public.requisitions to authenticated;
grant select, insert, update on public.requisition_items to authenticated;
grant select, insert, update on public.inventory_counts to authenticated;
grant select, insert, update on public.inventory_count_items to authenticated;
grant select, insert on public.inventory_movements to authenticated;
grant select on public.purchase_orders to authenticated;
grant select on public.purchase_order_items to authenticated;
grant select on public.manager_decisions to authenticated;
grant select on public.manager_decision_items to authenticated;
grant select on public.purchase_order_item_sources to authenticated;
grant select on public.receipts to authenticated;
grant select on public.receipt_items to authenticated;
grant select on public.consumption_records to authenticated;
grant select on public.demand_forecasts to authenticated;
grant select on public.purchase_recommendations to authenticated;
grant select, update on public.notifications to authenticated;

create policy roles_select_authenticated
on public.roles for select to authenticated
using (true);

create policy users_select_own
on public.users for select to authenticated
using (id = (select auth.uid()));

create policy user_store_roles_select_own
on public.user_store_roles for select to authenticated
using (user_id = (select auth.uid()));

create policy stores_select_members
on public.stores for select to authenticated
using (
  exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = stores.id
      and usr.user_id = (select auth.uid())
  )
);

create policy suppliers_select_authenticated
on public.suppliers for select to authenticated
using (true);

create policy products_select_store_members
on public.products for select to authenticated
using (
  exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = products.store_id
      and usr.user_id = (select auth.uid())
  )
);

create policy package_options_select_store_members
on public.product_package_options for select to authenticated
using (
  exists (
    select 1
    from public.products p
    join public.user_store_roles usr on usr.store_id = p.store_id
    where p.id = product_package_options.product_id
      and usr.user_id = (select auth.uid())
  )
);

create policy requisitions_select_store_members
on public.requisitions for select to authenticated
using (
  exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = requisitions.store_id
      and usr.user_id = (select auth.uid())
  )
);

create policy requisitions_insert_store_members
on public.requisitions for insert to authenticated
with check (
  created_by = (select auth.uid())
  and exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = requisitions.store_id
      and usr.user_id = (select auth.uid())
  )
);

create policy requisitions_update_own_drafts
on public.requisitions for update to authenticated
using (created_by = (select auth.uid()) and status = 'draft')
with check (created_by = (select auth.uid()) and status = 'draft');

create policy requisition_items_select_store_members
on public.requisition_items for select to authenticated
using (
  exists (
    select 1
    from public.requisitions r
    join public.user_store_roles usr on usr.store_id = r.store_id
    where r.id = requisition_items.requisition_id
      and usr.user_id = (select auth.uid())
  )
);

create policy requisition_items_insert_own_drafts
on public.requisition_items for insert to authenticated
with check (
  exists (
    select 1
    from public.requisitions r
    where r.id = requisition_items.requisition_id
      and r.created_by = (select auth.uid())
      and r.status = 'draft'
  )
);

create policy requisition_items_update_own_drafts
on public.requisition_items for update to authenticated
using (
  exists (
    select 1
    from public.requisitions r
    where r.id = requisition_items.requisition_id
      and r.created_by = (select auth.uid())
      and r.status = 'draft'
  )
)
with check (
  exists (
    select 1
    from public.requisitions r
    where r.id = requisition_items.requisition_id
      and r.created_by = (select auth.uid())
      and r.status = 'draft'
  )
);

create policy inventory_counts_select_store_members
on public.inventory_counts for select to authenticated
using (
  exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = inventory_counts.store_id
      and usr.user_id = (select auth.uid())
  )
);

create policy inventory_counts_insert_store_members
on public.inventory_counts for insert to authenticated
with check (
  created_by = (select auth.uid())
  and exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = inventory_counts.store_id
      and usr.user_id = (select auth.uid())
  )
);

create policy inventory_counts_update_store_members
on public.inventory_counts for update to authenticated
using (
  exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = inventory_counts.store_id
      and usr.user_id = (select auth.uid())
  )
)
with check (
  exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = inventory_counts.store_id
      and usr.user_id = (select auth.uid())
  )
);

create policy inventory_count_items_select_store_members
on public.inventory_count_items for select to authenticated
using (
  exists (
    select 1
    from public.inventory_counts c
    join public.user_store_roles usr on usr.store_id = c.store_id
    where c.id = inventory_count_items.inventory_count_id
      and usr.user_id = (select auth.uid())
  )
);

create policy inventory_count_items_insert_store_members
on public.inventory_count_items for insert to authenticated
with check (
  exists (
    select 1
    from public.inventory_counts c
    join public.user_store_roles usr on usr.store_id = c.store_id
    where c.id = inventory_count_items.inventory_count_id
      and usr.user_id = (select auth.uid())
  )
);

create policy inventory_count_items_update_store_members
on public.inventory_count_items for update to authenticated
using (
  exists (
    select 1
    from public.inventory_counts c
    join public.user_store_roles usr on usr.store_id = c.store_id
    where c.id = inventory_count_items.inventory_count_id
      and usr.user_id = (select auth.uid())
  )
)
with check (
  exists (
    select 1
    from public.inventory_counts c
    join public.user_store_roles usr on usr.store_id = c.store_id
    where c.id = inventory_count_items.inventory_count_id
      and usr.user_id = (select auth.uid())
  )
);

create policy inventory_movements_select_store_members
on public.inventory_movements for select to authenticated
using (
  exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = inventory_movements.store_id
      and usr.user_id = (select auth.uid())
  )
);

create policy inventory_movements_insert_store_members
on public.inventory_movements for insert to authenticated
with check (
  created_by = (select auth.uid())
  and exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = inventory_movements.store_id
      and usr.user_id = (select auth.uid())
  )
);

create policy purchase_orders_select_store_members
on public.purchase_orders for select to authenticated
using (
  exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = purchase_orders.store_id
      and usr.user_id = (select auth.uid())
  )
);

create policy purchase_order_items_select_store_members
on public.purchase_order_items for select to authenticated
using (
  exists (
    select 1
    from public.purchase_orders po
    join public.user_store_roles usr on usr.store_id = po.store_id
    where po.id = purchase_order_items.purchase_order_id
      and usr.user_id = (select auth.uid())
  )
);

create policy manager_decisions_select_store_members
on public.manager_decisions for select to authenticated
using (
  exists (
    select 1
    from public.requisitions r
    join public.user_store_roles usr on usr.store_id = r.store_id
    where r.id = manager_decisions.requisition_id
      and usr.user_id = (select auth.uid())
  )
);

create policy manager_decision_items_select_store_members
on public.manager_decision_items for select to authenticated
using (
  exists (
    select 1
    from public.manager_decisions md
    join public.requisitions r on r.id = md.requisition_id
    join public.user_store_roles usr on usr.store_id = r.store_id
    where md.id = manager_decision_items.manager_decision_id
      and usr.user_id = (select auth.uid())
  )
);

create policy purchase_order_item_sources_select_store_members
on public.purchase_order_item_sources for select to authenticated
using (
  exists (
    select 1
    from public.purchase_order_items poi
    join public.purchase_orders po on po.id = poi.purchase_order_id
    join public.user_store_roles usr on usr.store_id = po.store_id
    where poi.id = purchase_order_item_sources.purchase_order_item_id
      and usr.user_id = (select auth.uid())
  )
);

create policy receipts_select_store_members
on public.receipts for select to authenticated
using (
  exists (
    select 1
    from public.purchase_orders po
    join public.user_store_roles usr on usr.store_id = po.store_id
    where po.id = receipts.purchase_order_id
      and usr.user_id = (select auth.uid())
  )
);

create policy receipt_items_select_store_members
on public.receipt_items for select to authenticated
using (
  exists (
    select 1
    from public.receipts rc
    join public.purchase_orders po on po.id = rc.purchase_order_id
    join public.user_store_roles usr on usr.store_id = po.store_id
    where rc.id = receipt_items.receipt_id
      and usr.user_id = (select auth.uid())
  )
);

create policy consumption_records_select_store_members
on public.consumption_records for select to authenticated
using (
  exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = consumption_records.store_id
      and usr.user_id = (select auth.uid())
  )
);

create policy demand_forecasts_select_store_members
on public.demand_forecasts for select to authenticated
using (
  exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = demand_forecasts.store_id
      and usr.user_id = (select auth.uid())
  )
);

create policy purchase_recommendations_select_store_members
on public.purchase_recommendations for select to authenticated
using (
  exists (
    select 1
    from public.user_store_roles usr
    where usr.store_id = purchase_recommendations.store_id
      and usr.user_id = (select auth.uid())
  )
);

create policy notifications_select_own
on public.notifications for select to authenticated
using (user_id = (select auth.uid()));

create policy notifications_update_own
on public.notifications for update to authenticated
using (user_id = (select auth.uid()))
with check (user_id = (select auth.uid()));
