# Banco de dados

Migrations SQL, policies RLS, functions e seeds do Supabase ficam em
`supabase/`. A primeira migration já está criada:

```text
supabase/migrations/20260805003941_initial_schema.sql
```

A migration complementar da decisão do gestor está em:

```text
supabase/migrations/20260806120000_manager_decisions.sql
```

As operações transacionais de contagem e recebimento estão em:

```text
supabase/migrations/20260806130000_inventory_count_workflow.sql
supabase/migrations/20260806140000_receiving_workflow.sql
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

O banco é executado exclusivamente no Supabase Cloud. Para aplicar as
migrations, abra o **SQL Editor** do projeto e execute os arquivos em ordem:
primeiro `20260805003941_initial_schema.sql`, depois
`20260806120000_manager_decisions.sql`,
`20260806130000_inventory_count_workflow.sql` e, por último,
`20260806140000_receiving_workflow.sql`.

A migration de contagem adiciona `counted_at`, abre os itens ativos do mês e
fecha a contagem gerando o ajuste no livro-razão. A migration de recebimento
valida a conferência, registra avarias, atualiza o status do pedido e lança
somente as unidades aceitas no estoque.

Para facilitar a aplicação manual no projeto que já possui a migration inicial,
o arquivo `supabase/sql/20260806150000_cloud_workflows.sql` reúne essas três
migrations pendentes em uma única consulta.

Não usamos Supabase CLI, Docker, banco local ou `supabase link` neste projeto.

Antes do primeiro uso, configure `INITIAL_SETUP_TOKEN` no backend e use a tela
`/setup` do sistema. A rota `POST /api/v1/onboarding/bootstrap` cria no
Supabase Auth o primeiro usuário e, na mesma operação de aplicação, cria o
perfil em `public.users`, a loja e o papel `manager` em
`public.user_store_roles`. Não há criação manual de usuário pelo Dashboard ou
por SQL.
