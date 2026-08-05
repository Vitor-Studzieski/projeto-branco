# Banco de dados

Migrations SQL, policies RLS, functions e seeds do Supabase ficam em
`supabase/`. A primeira migration já está criada:

```text
supabase/migrations/20260805003941_initial_schema.sql
```

Ela é a fonte de verdade do schema inicial do MVP. O modelo cobre:

- identidade e autorização por loja: `users`, `roles`, `stores` e
  `user_store_roles`;
- catálogo: `products`, `suppliers` e `product_package_options`;
- operação: `requisitions`, `requisition_items`, `inventory_counts`,
  `inventory_count_items`, `inventory_movements`, `receipts` e seus itens;
- compras: `purchase_orders`, `purchase_order_items`, decisões gerenciais e
  origens das linhas do pedido;
- planejamento: consumo, previsões e recomendações;
- governança: `audit_logs`, `notifications` e `idempotency_keys`.

## Regras obrigatórias

- IDs são UUID; datas de negócio usam `timestamptz` e o fuso operacional é
  `America/Sao_Paulo`.
- Valores monetários usam `numeric(12,2)` e quantidades não podem ser
  negativas, exceto o delta assinado de movimentos de estoque.
- Toda tabela no schema `public` está com RLS habilitado.
- O frontend acessa dados com sessão autenticada e nunca recebe a
  `SUPABASE_SERVICE_ROLE_KEY`.
- Operações administrativas e transições de workflow passam pelo backend
  Python, usando a service role somente no servidor.

## Aplicação no Supabase Cloud

O banco é executado exclusivamente no Supabase Cloud. Para aplicar a migration,
abra o **SQL Editor** do projeto, cole o conteúdo de
`supabase/migrations/20260805003941_initial_schema.sql` e execute a query.

Não usamos Supabase CLI, Docker, banco local ou `supabase link` neste projeto.

Antes do primeiro uso, configure `INITIAL_SETUP_TOKEN` no backend e use a tela
`/setup` do sistema. A rota `POST /api/v1/onboarding/bootstrap` cria no
Supabase Auth o primeiro usuário e, na mesma operação de aplicação, cria o
perfil em `public.users`, a loja e o papel `manager` em
`public.user_store_roles`. Não há criação manual de usuário pelo Dashboard ou
por SQL.
