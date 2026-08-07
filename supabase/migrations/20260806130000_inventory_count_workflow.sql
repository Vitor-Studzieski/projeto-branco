-- Contagem mensal: abertura de itens, lançamento e ajuste transacional do saldo.

alter table public.inventory_count_items
  add column if not exists counted_at timestamptz;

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
    select 1
    from public.user_store_roles usr
    join public.roles role on role.id = usr.role_id
    where usr.user_id = p_created_by
      and usr.store_id = p_store_id
      and role.slug in ('kitchen', 'manager')
  ) then
    raise exception using errcode = '42501', message = 'Somente cozinha ou gestores podem abrir a contagem.';
  end if;

  select * into existing_count
  from public.inventory_counts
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
  select created_count.id, product.id, 0, null
  from public.products product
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
  select * into count_row
  from public.inventory_counts
  where id = p_count_id
  for update;

  if not found then
    raise exception using errcode = 'P0002', message = 'A contagem não foi encontrada.';
  end if;

  if not exists (
    select 1
    from public.user_store_roles usr
    join public.roles role on role.id = usr.role_id
    where usr.user_id = p_closed_by
      and usr.store_id = count_row.store_id
      and role.slug in ('kitchen', 'manager')
  ) then
    raise exception using errcode = '42501', message = 'Somente cozinha ou gestores podem fechar a contagem.';
  end if;

  if p_idempotency_key is not null then
    request_hash := md5(p_count_id::text || ':close');
    select * into idempotency_row
    from public.idempotency_keys
    where key = p_idempotency_key
      and user_id = p_closed_by
      and route = 'inventory-count.close'
    for update;

    if found then
      if idempotency_row.request_hash <> request_hash then
        raise exception using errcode = '22023', message = 'A Idempotency-Key já foi usada com outro conteúdo.';
      end if;
      if idempotency_row.response_body is not null then
        return count_row;
      end if;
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

  for item_row in
    select product_id, counted_units
    from public.inventory_count_items
    where inventory_count_id = p_count_id
  loop
    select coalesce(sum(movement.quantity_delta), 0)
      into current_balance
    from public.inventory_movements movement
    where movement.store_id = count_row.store_id
      and movement.product_id = item_row.product_id;

    adjustment := item_row.counted_units - current_balance;
    if adjustment <> 0 then
      insert into public.inventory_movements (
        store_id, product_id, quantity_delta, movement_type, source_type, source_id, created_by
      ) values (
        count_row.store_id,
        item_row.product_id,
        adjustment,
        'count_adjustment',
        'inventory_count',
        p_count_id,
        p_closed_by
      );
    end if;
  end loop;

  update public.inventory_counts
  set status = 'closed', closed_at = now()
  where id = p_count_id
  returning * into count_row;

  if p_idempotency_key is not null then
    update public.idempotency_keys
    set response_status = 200, response_body = to_jsonb(count_row)
    where key = p_idempotency_key
      and user_id = p_closed_by
      and route = 'inventory-count.close';
  end if;

  return count_row;
end;
$$;

revoke all on function public.open_inventory_count(uuid, uuid, date) from public, anon, authenticated;
grant execute on function public.open_inventory_count(uuid, uuid, date) to service_role;
revoke all on function public.close_inventory_count(uuid, uuid, text) from public, anon, authenticated;
grant execute on function public.close_inventory_count(uuid, uuid, text) to service_role;
