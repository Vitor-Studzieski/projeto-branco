-- Arquivo auxiliar para execução manual no Supabase Cloud.
--
-- A migration inicial (20260805003941_initial_schema.sql) já deve estar
-- aplicada no projeto. Este arquivo reúne as três migrations seguintes para
-- execução em uma única consulta no SQL Editor:
-- 1) decisão do gestor;
-- 2) contagem mensal;
-- 3) recebimento e entrada no estoque.
--
-- Não execute este arquivo junto com as três migrations individuais depois de
-- aplicá-lo. Ele existe apenas para facilitar a aplicação manual no Cloud.

-- ================================================================
-- 1. Decisão transacional do gestor
-- ================================================================

create or replace function public.decide_requisition(
  p_requisition_id uuid,
  p_decided_by uuid,
  p_justification text default null,
  p_items jsonb default '[]'::jsonb
)
returns public.requisitions
language plpgsql
set search_path = public, pg_catalog
as $$
declare
  target_requisition public.requisitions;
  target_item public.requisition_items;
  created_decision public.manager_decisions;
  item jsonb;
  requisition_item_id uuid;
  approved_units integer;
  rejection_reason text;
  decision_status public.manager_decision_status;
  requested_total integer := 0;
  approved_total integer := 0;
  expected_item_count integer;
begin
  select r.* into target_requisition
  from public.requisitions r where r.id = p_requisition_id;

  if not found then
    raise exception using errcode = 'P0002', message = 'A solicitação não foi encontrada.';
  end if;

  if not exists (
    select 1 from public.user_store_roles usr
    join public.roles role on role.id = usr.role_id
    where usr.user_id = p_decided_by
      and usr.store_id = target_requisition.store_id
      and role.slug = 'manager'
  ) then
    raise exception using errcode = '42501', message = 'Somente gestores da loja podem decidir a solicitação.';
  end if;

  if target_requisition.status not in ('sent', 'under_review') then
    raise exception using errcode = '55000', message = 'A solicitação não está disponível para decisão.';
  end if;

  if jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 then
    raise exception using errcode = '22023', message = 'A decisão precisa informar todos os itens da solicitação.';
  end if;

  select count(*) into expected_item_count
  from public.requisition_items ri where ri.requisition_id = p_requisition_id;

  if jsonb_array_length(p_items) <> expected_item_count then
    raise exception using errcode = '22023', message = 'A decisão precisa conter exatamente todos os itens da solicitação.';
  end if;

  if exists (
    select item->>'requisition_item_id' from jsonb_array_elements(p_items) as items(item)
    group by item->>'requisition_item_id' having count(*) > 1
  ) then
    raise exception using errcode = '22023', message = 'Um item não pode aparecer mais de uma vez na decisão.';
  end if;

  for item in select value from jsonb_array_elements(p_items)
  loop
    begin
      requisition_item_id := (item->>'requisition_item_id')::uuid;
      approved_units := (item->>'approved_units')::integer;
    exception when invalid_text_representation then
      raise exception using errcode = '22023', message = 'Item ou quantidade aprovada inválida.';
    end;

    select ri.* into target_item from public.requisition_items ri
    where ri.id = requisition_item_id and ri.requisition_id = p_requisition_id;
    if not found then
      raise exception using errcode = '22023', message = 'A decisão contém item que não pertence à solicitação.';
    end if;
    if approved_units is null or approved_units < 0 then
      raise exception using errcode = '22023', message = 'A quantidade aprovada não pode ser negativa.';
    end if;
    if approved_units > target_item.requested_units then
      raise exception using errcode = '22023', message = 'A quantidade aprovada não pode superar a quantidade solicitada.';
    end if;

    rejection_reason := nullif(trim(item->>'rejection_reason'), '');
    if approved_units = 0 and rejection_reason is null then
      raise exception using errcode = '22023', message = 'Todo item rejeitado precisa de uma justificativa.';
    end if;
    requested_total := requested_total + target_item.requested_units;
    approved_total := approved_total + approved_units;
  end loop;

  if approved_total = 0 then
    decision_status := 'rejected';
  elsif approved_total = requested_total then
    decision_status := 'approved';
  else
    decision_status := 'partially_approved';
  end if;

  insert into public.manager_decisions (requisition_id, decided_by, status, justification)
  values (p_requisition_id, p_decided_by, decision_status, nullif(trim(p_justification), ''))
  returning * into created_decision;

  for item in select value from jsonb_array_elements(p_items)
  loop
    requisition_item_id := (item->>'requisition_item_id')::uuid;
    approved_units := (item->>'approved_units')::integer;
    rejection_reason := nullif(trim(item->>'rejection_reason'), '');
    select ri.* into target_item from public.requisition_items ri where ri.id = requisition_item_id;
    insert into public.manager_decision_items (
      manager_decision_id, requisition_item_id, suggested_units, approved_units, rejection_reason
    ) values (
      created_decision.id, requisition_item_id, target_item.requested_units, approved_units, rejection_reason
    );
  end loop;

  update public.requisitions
  set status = case decision_status
    when 'approved' then 'approved'::public.requisition_status
    when 'partially_approved' then 'partially_approved'::public.requisition_status
    else 'rejected'::public.requisition_status
  end, decided_at = now()
  where id = p_requisition_id;

  select r.* into target_requisition from public.requisitions r where r.id = p_requisition_id;
  return target_requisition;
end;
$$;

revoke all on function public.decide_requisition(uuid, uuid, text, jsonb) from public, anon, authenticated;
grant execute on function public.decide_requisition(uuid, uuid, text, jsonb) to service_role;

-- ================================================================
-- 2. Contagem mensal e ajuste transacional
-- ================================================================

alter table public.inventory_count_items add column if not exists counted_at timestamptz;

create index if not exists inventory_count_items_counted_at_idx
  on public.inventory_count_items (inventory_count_id, counted_at);

create or replace function public.open_inventory_count(
  p_store_id uuid,
  p_created_by uuid,
  p_reference_month date
)
returns public.inventory_counts
language plpgsql
set search_path = public, pg_catalog
as $$
declare
  existing_count public.inventory_counts;
  created_count public.inventory_counts;
begin
  if p_reference_month <> date_trunc('month', p_reference_month)::date then
    raise exception using errcode = '22023', message = 'A referência deve ser o primeiro dia do mês.';
  end if;
  if not exists (
    select 1 from public.user_store_roles usr
    join public.roles role on role.id = usr.role_id
    where usr.user_id = p_created_by and usr.store_id = p_store_id
      and role.slug in ('kitchen', 'manager')
  ) then
    raise exception using errcode = '42501', message = 'Somente cozinha ou gestores podem abrir a contagem.';
  end if;

  select * into existing_count from public.inventory_counts
  where store_id = p_store_id and reference_month = p_reference_month;
  if found then
    if existing_count.status <> 'open' then
      raise exception using errcode = '55000', message = 'O mês informado já possui uma contagem fechada.';
    end if;
    return existing_count;
  end if;

  insert into public.inventory_counts (store_id, reference_month, created_by)
  values (p_store_id, p_reference_month, p_created_by)
  returning * into created_count;

  insert into public.inventory_count_items (inventory_count_id, product_id, counted_units, counted_at)
  select created_count.id, product.id, 0, null from public.products product
  where product.store_id = p_store_id and product.active = true;
  return created_count;
end;
$$;

create or replace function public.close_inventory_count(
  p_count_id uuid,
  p_closed_by uuid,
  p_idempotency_key text default null
)
returns public.inventory_counts
language plpgsql
set search_path = public, pg_catalog
as $$
declare
  count_row public.inventory_counts;
  item_row record;
  current_balance integer;
  adjustment integer;
  idempotency_row public.idempotency_keys;
  request_hash text;
begin
  select * into count_row from public.inventory_counts where id = p_count_id for update;
  if not found then
    raise exception using errcode = 'P0002', message = 'A contagem não foi encontrada.';
  end if;
  if not exists (
    select 1 from public.user_store_roles usr
    join public.roles role on role.id = usr.role_id
    where usr.user_id = p_closed_by and usr.store_id = count_row.store_id
      and role.slug in ('kitchen', 'manager')
  ) then
    raise exception using errcode = '42501', message = 'Somente cozinha ou gestores podem fechar a contagem.';
  end if;

  if p_idempotency_key is not null then
    request_hash := md5(p_count_id::text || ':close');
    select * into idempotency_row from public.idempotency_keys
    where key = p_idempotency_key and user_id = p_closed_by
      and route = 'inventory-count.close' for update;
    if found then
      if idempotency_row.request_hash <> request_hash then
        raise exception using errcode = '22023', message = 'A Idempotency-Key já foi usada com outro conteúdo.';
      end if;
      if idempotency_row.response_body is not null then return count_row; end if;
      raise exception using errcode = '55000', message = 'A operação de fechamento ainda está em processamento.';
    end if;
    insert into public.idempotency_keys (key, user_id, route, request_hash, expires_at)
    values (p_idempotency_key, p_closed_by, 'inventory-count.close', request_hash, now() + interval '24 hours');
  end if;

  if count_row.status <> 'open' then
    raise exception using errcode = '55000', message = 'Somente contagens abertas podem ser fechadas.';
  end if;
  if exists (
    select 1 from public.inventory_count_items
    where inventory_count_id = p_count_id and counted_at is null
  ) then
    raise exception using errcode = '22023', message = 'Todos os itens precisam ser contados antes do fechamento.';
  end if;

  for item_row in select product_id, counted_units from public.inventory_count_items
    where inventory_count_id = p_count_id
  loop
    select coalesce(sum(movement.quantity_delta), 0) into current_balance
    from public.inventory_movements movement
    where movement.store_id = count_row.store_id and movement.product_id = item_row.product_id;
    adjustment := item_row.counted_units - current_balance;
    if adjustment <> 0 then
      insert into public.inventory_movements (
        store_id, product_id, quantity_delta, movement_type, source_type, source_id, created_by
      ) values (
        count_row.store_id, item_row.product_id, adjustment, 'count_adjustment',
        'inventory_count', p_count_id, p_closed_by
      );
    end if;
  end loop;

  update public.inventory_counts set status = 'closed', closed_at = now()
  where id = p_count_id returning * into count_row;
  if p_idempotency_key is not null then
    update public.idempotency_keys set response_status = 200, response_body = to_jsonb(count_row)
    where key = p_idempotency_key and user_id = p_closed_by and route = 'inventory-count.close';
  end if;
  return count_row;
end;
$$;

revoke all on function public.open_inventory_count(uuid, uuid, date) from public, anon, authenticated;
grant execute on function public.open_inventory_count(uuid, uuid, date) to service_role;
revoke all on function public.close_inventory_count(uuid, uuid, text) from public, anon, authenticated;
grant execute on function public.close_inventory_count(uuid, uuid, text) to service_role;

-- ================================================================
-- 3. Recebimento e entrada das unidades aceitas
-- ================================================================

create or replace function public.register_receipt(
  p_purchase_order_id uuid,
  p_received_by uuid,
  p_notes text default null,
  p_items jsonb default '[]'::jsonb,
  p_idempotency_key text default null
)
returns public.receipts
language plpgsql
set search_path = public, pg_catalog
as $$
declare
  order_row public.purchase_orders;
  receipt_row public.receipts;
  item jsonb;
  item_id uuid;
  received_units integer;
  accepted_units integer;
  damaged_units integer;
  ordered_units integer;
  previously_received integer;
  has_positive_item boolean := false;
  all_received boolean;
  has_damage boolean;
  idempotency_row public.idempotency_keys;
  request_hash text;
begin
  if jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 then
    raise exception using errcode = '22023', message = 'O recebimento precisa ter pelo menos um item.';
  end if;
  select * into order_row from public.purchase_orders where id = p_purchase_order_id for update;
  if not found then
    raise exception using errcode = 'P0002', message = 'O pedido de compra não foi encontrado.';
  end if;
  if not exists (
    select 1 from public.user_store_roles usr
    join public.roles role on role.id = usr.role_id
    where usr.user_id = p_received_by and usr.store_id = order_row.store_id
      and role.slug in ('receiving', 'manager')
  ) then
    raise exception using errcode = '42501', message = 'Somente recebimento ou gestores podem registrar a conferência.';
  end if;

  if p_idempotency_key is not null then
    request_hash := md5(p_purchase_order_id::text || p_items::text || coalesce(p_notes, ''));
    select * into idempotency_row from public.idempotency_keys
    where key = p_idempotency_key and user_id = p_received_by
      and route = 'receiving.register' for update;
    if found then
      if idempotency_row.request_hash <> request_hash then
        raise exception using errcode = '22023', message = 'A Idempotency-Key já foi usada com outro conteúdo.';
      end if;
      if idempotency_row.response_body is not null then
        select * into receipt_row from public.receipts
        where id = (idempotency_row.response_body->>'id')::uuid;
        return receipt_row;
      end if;
      raise exception using errcode = '55000', message = 'A operação de recebimento ainda está em processamento.';
    end if;
    insert into public.idempotency_keys (key, user_id, route, request_hash, expires_at)
    values (p_idempotency_key, p_received_by, 'receiving.register', request_hash, now() + interval '24 hours');
  end if;

  if order_row.status not in ('awaiting_delivery', 'partially_received', 'overdue') then
    raise exception using errcode = '55000', message = 'O pedido não está disponível para recebimento.';
  end if;
  if exists (
    select item->>'purchase_order_item_id' from jsonb_array_elements(p_items) as items(item)
    group by item->>'purchase_order_item_id' having count(*) > 1
  ) then
    raise exception using errcode = '22023', message = 'Cada item do pedido deve aparecer uma única vez.';
  end if;

  insert into public.receipts (purchase_order_id, received_by, notes)
  values (p_purchase_order_id, p_received_by, nullif(trim(p_notes), ''))
  returning * into receipt_row;

  for item in select value from jsonb_array_elements(p_items)
  loop
    begin
      item_id := (item->>'purchase_order_item_id')::uuid;
      received_units := (item->>'received_units')::integer;
      accepted_units := (item->>'accepted_units')::integer;
      damaged_units := coalesce((item->>'damaged_units')::integer, 0);
    exception when invalid_text_representation or null_value_not_allowed then
      raise exception using errcode = '22023', message = 'Item ou quantidade inválida no recebimento.';
    end;
    if received_units < 0 or accepted_units < 0 or damaged_units < 0
      or accepted_units + damaged_units > received_units then
      raise exception using errcode = '22023', message = 'As quantidades da conferência são inválidas.';
    end if;
    if received_units > 0 then has_positive_item := true; end if;

    select poi.ordered_units into ordered_units from public.purchase_order_items poi
    where poi.id = item_id and poi.purchase_order_id = p_purchase_order_id;
    if not found then
      raise exception using errcode = '22023', message = 'O item não pertence ao pedido informado.';
    end if;
    select coalesce(sum(ri.received_units), 0) into previously_received
    from public.receipt_items ri join public.receipts rc on rc.id = ri.receipt_id
    where ri.purchase_order_item_id = item_id and rc.purchase_order_id = p_purchase_order_id;
    if previously_received + received_units > ordered_units then
      raise exception using errcode = '22023', message = 'O recebimento supera a quantidade pedida.';
    end if;

    insert into public.receipt_items (
      receipt_id, purchase_order_item_id, received_units, accepted_units, damaged_units, notes
    ) values (
      receipt_row.id, item_id, received_units, accepted_units, damaged_units,
      nullif(trim(item->>'notes'), '')
    );
    if accepted_units > 0 then
      insert into public.inventory_movements (
        store_id, product_id, quantity_delta, movement_type, source_type, source_id, created_by
      )
      select order_row.store_id, poi.product_id, accepted_units, 'receipt', 'receipt', receipt_row.id, p_received_by
      from public.purchase_order_items poi where poi.id = item_id;
    end if;
  end loop;

  if not has_positive_item then
    raise exception using errcode = '22023', message = 'Informe pelo menos uma unidade recebida.';
  end if;
  select not exists (
    select 1 from public.purchase_order_items poi
    where poi.purchase_order_id = p_purchase_order_id
      and (select coalesce(sum(ri.received_units), 0)
           from public.receipt_items ri join public.receipts rc on rc.id = ri.receipt_id
           where ri.purchase_order_item_id = poi.id) < poi.ordered_units
  ) into all_received;
  select exists (
    select 1 from public.receipt_items ri join public.receipts rc on rc.id = ri.receipt_id
    where rc.purchase_order_id = p_purchase_order_id and ri.damaged_units > 0
  ) into has_damage;

  update public.purchase_orders set status = case
    when all_received and has_damage then 'closed_with_divergence'::public.purchase_order_status
    when all_received then 'received'::public.purchase_order_status
    else 'partially_received'::public.purchase_order_status
  end where id = p_purchase_order_id;
  if p_idempotency_key is not null then
    update public.idempotency_keys set response_status = 201, response_body = to_jsonb(receipt_row)
    where key = p_idempotency_key and user_id = p_received_by and route = 'receiving.register';
  end if;
  return receipt_row;
end;
$$;

revoke all on function public.register_receipt(uuid, uuid, text, jsonb, text) from public, anon, authenticated;
grant execute on function public.register_receipt(uuid, uuid, text, jsonb, text) to service_role;
