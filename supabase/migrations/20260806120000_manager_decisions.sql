-- Decisão transacional do gestor sobre uma solicitação enviada.
--
-- O backend chama esta RPC com a service_role depois de validar o Bearer token.
-- A função ainda valida loja, papel, estado, itens e quantidades no PostgreSQL.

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
  select r.*
    into target_requisition
    from public.requisitions r
   where r.id = p_requisition_id;

  if not found then
    raise exception using
      errcode = 'P0002',
      message = 'A solicitação não foi encontrada.';
  end if;

  if not exists (
    select 1
      from public.user_store_roles usr
      join public.roles role on role.id = usr.role_id
     where usr.user_id = p_decided_by
       and usr.store_id = target_requisition.store_id
       and role.slug = 'manager'
  ) then
    raise exception using
      errcode = '42501',
      message = 'Somente gestores da loja podem decidir a solicitação.';
  end if;

  if target_requisition.status not in ('sent', 'under_review') then
    raise exception using
      errcode = '55000',
      message = 'A solicitação não está disponível para decisão.';
  end if;

  if jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 then
    raise exception using
      errcode = '22023',
      message = 'A decisão precisa informar todos os itens da solicitação.';
  end if;

  select count(*)
    into expected_item_count
    from public.requisition_items ri
   where ri.requisition_id = p_requisition_id;

  if jsonb_array_length(p_items) <> expected_item_count then
    raise exception using
      errcode = '22023',
      message = 'A decisão precisa conter exatamente todos os itens da solicitação.';
  end if;

  if exists (
    select item->>'requisition_item_id'
      from jsonb_array_elements(p_items) as items(item)
     group by item->>'requisition_item_id'
    having count(*) > 1
  ) then
    raise exception using
      errcode = '22023',
      message = 'Um item não pode aparecer mais de uma vez na decisão.';
  end if;

  for item in select value from jsonb_array_elements(p_items)
  loop
    begin
      requisition_item_id := (item->>'requisition_item_id')::uuid;
      approved_units := (item->>'approved_units')::integer;
    exception when invalid_text_representation then
      raise exception using
        errcode = '22023',
        message = 'Item ou quantidade aprovada inválida.';
    end;

    select ri.*
      into target_item
      from public.requisition_items ri
     where ri.id = requisition_item_id
       and ri.requisition_id = p_requisition_id;

    if not found then
      raise exception using
        errcode = '22023',
        message = 'A decisão contém item que não pertence à solicitação.';
    end if;

    if approved_units is null or approved_units < 0 then
      raise exception using
        errcode = '22023',
        message = 'A quantidade aprovada não pode ser negativa.';
    end if;

    if approved_units > target_item.requested_units then
      raise exception using
        errcode = '22023',
        message = 'A quantidade aprovada não pode superar a quantidade solicitada.';
    end if;

    rejection_reason := nullif(trim(item->>'rejection_reason'), '');
    if approved_units = 0 and rejection_reason is null then
      raise exception using
        errcode = '22023',
        message = 'Todo item rejeitado precisa de uma justificativa.';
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

  insert into public.manager_decisions (
    requisition_id,
    decided_by,
    status,
    justification
  )
  values (
    p_requisition_id,
    p_decided_by,
    decision_status,
    nullif(trim(p_justification), '')
  )
  returning * into created_decision;

  for item in select value from jsonb_array_elements(p_items)
  loop
    requisition_item_id := (item->>'requisition_item_id')::uuid;
    approved_units := (item->>'approved_units')::integer;
    rejection_reason := nullif(trim(item->>'rejection_reason'), '');

    select ri.*
      into target_item
      from public.requisition_items ri
     where ri.id = requisition_item_id;

    insert into public.manager_decision_items (
      manager_decision_id,
      requisition_item_id,
      suggested_units,
      approved_units,
      rejection_reason
    )
    values (
      created_decision.id,
      requisition_item_id,
      target_item.requested_units,
      approved_units,
      rejection_reason
    );
  end loop;

  update public.requisitions
     set status = case decision_status
       when 'approved' then 'approved'::public.requisition_status
       when 'partially_approved' then 'partially_approved'::public.requisition_status
       else 'rejected'::public.requisition_status
     end,
         decided_at = now()
   where id = p_requisition_id;

  select r.*
    into target_requisition
    from public.requisitions r
   where r.id = p_requisition_id;

  return target_requisition;
end;
$$;

revoke all on function public.decide_requisition(uuid, uuid, text, jsonb)
  from public, anon, authenticated;
grant execute on function public.decide_requisition(uuid, uuid, text, jsonb)
  to service_role;
