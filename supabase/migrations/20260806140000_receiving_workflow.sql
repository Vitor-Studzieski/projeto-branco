-- Recebimento: conferência, divergência e entrada das unidades aceitas no estoque.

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

  select * into order_row
  from public.purchase_orders
  where id = p_purchase_order_id
  for update;

  if not found then
    raise exception using errcode = 'P0002', message = 'O pedido de compra não foi encontrado.';
  end if;

  if not exists (
    select 1
    from public.user_store_roles usr
    join public.roles role on role.id = usr.role_id
    where usr.user_id = p_received_by
      and usr.store_id = order_row.store_id
      and role.slug in ('receiving', 'manager')
  ) then
    raise exception using errcode = '42501', message = 'Somente recebimento ou gestores podem registrar a conferência.';
  end if;

  if p_idempotency_key is not null then
    request_hash := md5(p_purchase_order_id::text || p_items::text || coalesce(p_notes, ''));
    select * into idempotency_row
    from public.idempotency_keys
    where key = p_idempotency_key
      and user_id = p_received_by
      and route = 'receiving.register'
    for update;

    if found then
      if idempotency_row.request_hash <> request_hash then
        raise exception using errcode = '22023', message = 'A Idempotency-Key já foi usada com outro conteúdo.';
      end if;
      if idempotency_row.response_body is not null then
        select * into receipt_row
        from public.receipts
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
    select item->>'purchase_order_item_id'
    from jsonb_array_elements(p_items) as items(item)
    group by item->>'purchase_order_item_id'
    having count(*) > 1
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
    if received_units > 0 then
      has_positive_item := true;
    end if;

    select poi.ordered_units into ordered_units
    from public.purchase_order_items poi
    where poi.id = item_id and poi.purchase_order_id = p_purchase_order_id;
    if not found then
      raise exception using errcode = '22023', message = 'O item não pertence ao pedido informado.';
    end if;

    select coalesce(sum(ri.received_units), 0) into previously_received
    from public.receipt_items ri
    join public.receipts rc on rc.id = ri.receipt_id
    where ri.purchase_order_item_id = item_id
      and rc.purchase_order_id = p_purchase_order_id;

    if previously_received + received_units > ordered_units then
      raise exception using errcode = '22023', message = 'O recebimento supera a quantidade pedida.';
    end if;

    insert into public.receipt_items (
      receipt_id, purchase_order_item_id, received_units, accepted_units, damaged_units, notes
    ) values (
      receipt_row.id,
      item_id,
      received_units,
      accepted_units,
      damaged_units,
      nullif(trim(item->>'notes'), '')
    );

    if accepted_units > 0 then
      insert into public.inventory_movements (
        store_id, product_id, quantity_delta, movement_type, source_type, source_id, created_by
      )
      select order_row.store_id, poi.product_id, accepted_units, 'receipt', 'receipt', receipt_row.id, p_received_by
      from public.purchase_order_items poi
      where poi.id = item_id;
    end if;
  end loop;

  if not has_positive_item then
    raise exception using errcode = '22023', message = 'Informe pelo menos uma unidade recebida.';
  end if;

  select not exists (
    select 1
    from public.purchase_order_items poi
    where poi.purchase_order_id = p_purchase_order_id
      and (
        select coalesce(sum(ri.received_units), 0)
        from public.receipt_items ri
        join public.receipts rc on rc.id = ri.receipt_id
        where ri.purchase_order_item_id = poi.id
      ) < poi.ordered_units
  ) into all_received;

  select exists (
    select 1
    from public.receipt_items ri
    join public.receipts rc on rc.id = ri.receipt_id
    where rc.purchase_order_id = p_purchase_order_id and ri.damaged_units > 0
  ) into has_damage;

  update public.purchase_orders
  set status = case
    when all_received and has_damage then 'closed_with_divergence'::public.purchase_order_status
    when all_received then 'received'::public.purchase_order_status
    else 'partially_received'::public.purchase_order_status
  end
  where id = p_purchase_order_id;

  if p_idempotency_key is not null then
    update public.idempotency_keys
    set response_status = 201, response_body = to_jsonb(receipt_row)
    where key = p_idempotency_key
      and user_id = p_received_by
      and route = 'receiving.register';
  end if;

  return receipt_row;
end;
$$;

revoke all on function public.register_receipt(uuid, uuid, text, jsonb, text) from public, anon, authenticated;
grant execute on function public.register_receipt(uuid, uuid, text, jsonb, text) to service_role;
