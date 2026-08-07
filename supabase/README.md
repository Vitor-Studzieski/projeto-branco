# Supabase

O projeto usa Supabase PostgreSQL, Auth e Storage. Esta pasta contém somente os
artefatos versionados do banco:

```text
supabase/
├── migrations/   # alterações de schema versionadas
├── policies/     # policies RLS complementares por domínio
├── functions/    # funções SQL/RPC ou Edge Functions
└── seed/         # dados iniciais de desenvolvimento
```

## Migration inicial

O schema inicial está em
`supabase/migrations/20260805003941_initial_schema.sql`. A decisão transacional
do gestor foi adicionada em
`supabase/migrations/20260806120000_manager_decisions.sql`. As transações de
contagem e recebimento estão em
`20260806130000_inventory_count_workflow.sql` e
`20260806140000_receiving_workflow.sql`.

- autenticação de aplicação (`users`, `roles`, `stores`, `user_store_roles`);
- produtos, fornecedores e opções de embalagem;
- solicitações, decisões gerenciais e pedidos de compra;
- contagens, movimentos, recebimentos e consumo;
- previsões, recomendações, notificações, auditoria e idempotência;
- constraints, índices, timestamps automáticos e RLS.

As policies principais estão na própria migration para que schema e segurança
sejam aplicados atomicamente. A pasta `policies/` fica reservada para policies
ou funções específicas que forem extraídas quando houver necessidade.

O banco de produção será um projeto Supabase hospedado; frontend e API não
exigem Docker em execução contínua.

## Aplicação no Supabase Cloud

O projeto usa exclusivamente o Supabase Cloud. Não utilizaremos Supabase CLI,
Docker, `supabase link`, banco local ou `supabase db push`.

Para aplicar uma migration:

1. Abra o projeto no Supabase Dashboard.
2. Acesse **SQL Editor** e crie uma nova query.
3. Copie e execute primeiro
   `supabase/migrations/20260805003941_initial_schema.sql`.
4. Em uma nova query, copie e execute
   `supabase/migrations/20260806120000_manager_decisions.sql`.
5. Execute `supabase/migrations/20260806130000_inventory_count_workflow.sql`.
6. Execute `supabase/migrations/20260806140000_receiving_workflow.sql`.
7. Confirme as tabelas, as RPCs em **Database → Functions** e as policies em **Authentication →
   Policies**.

Como a migration inicial já foi executada neste projeto, também é possível
executar em uma única consulta o arquivo auxiliar
`supabase/sql/20260806150000_cloud_workflows.sql`. Ele reúne as três migrations
pendentes: decisão do gestor, contagem e recebimento. Não execute o arquivo
auxiliar junto com essas três migrations individuais.

As migrations continuam versionadas no repositório como histórico e fonte de
verdade. Qualquer alteração futura deve ser adicionada a um novo arquivo de
migration e também executada no SQL Editor do projeto Cloud.

Nunca versionar credenciais reais nem expor a `service_role` ao navegador. A
service role só é lida por `backend/.env` e usada pelo cliente administrativo
do backend.
