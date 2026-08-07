# Configuração

Consulte o [README principal](../../README.md), o [README do backend](../../backend/README.md)
e o [README do Supabase](../../supabase/README.md) para preparar o ambiente.

## Variáveis de ambiente

O arquivo `.env` fica na raiz de cada aplicação, porque frontend e backend têm
responsabilidades diferentes:

```text
frontend/.env.local  # apenas variáveis públicas NEXT_PUBLIC_*
backend/.env         # credenciais do servidor, incluindo service role
```

Backend mínimo:

```dotenv
APP_ENV=development
API_PUBLIC_URL=http://localhost:8000
FRONTEND_ORIGIN=http://localhost:3000
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_PUBLISHABLE_KEY=<publishable-key>
SUPABASE_SERVICE_ROLE_KEY=<service-role-key>
```

Frontend mínimo:

```dotenv
NEXT_PUBLIC_SUPABASE_URL=https://<project-ref>.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=<publishable-key>
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

`SUPABASE_SERVICE_ROLE_KEY` não pode começar com `NEXT_PUBLIC_`, não deve ser
copiada para o frontend e não deve ser versionada. `SENTRY_DSN` é opcional e
pode permanecer vazio enquanto observabilidade não estiver habilitada.

## Primeira configuração do banco Cloud

1. Abra o projeto Supabase Cloud no Dashboard.
2. Acesse **SQL Editor**.
3. Execute o conteúdo de
   `supabase/migrations/20260805003941_initial_schema.sql`.
4. Execute também o conteúdo de
   `supabase/migrations/20260806120000_manager_decisions.sql`.
5. Execute `supabase/migrations/20260806130000_inventory_count_workflow.sql`.
6. Execute `supabase/migrations/20260806140000_receiving_workflow.sql`.
7. Confirme as tabelas, grants, policies e RPCs no Dashboard.
8. No serviço frontend, configure `NEXT_PUBLIC_API_URL=/api` e as duas
   variáveis públicas do Supabase.
9. Valide `/health`, `/login` e o fluxo autenticado com um usuário de
   desenvolvimento já provisionado no ambiente controlado.

Como alternativa aos passos 4–6, se a migration inicial já estiver aplicada,
execute uma única vez o arquivo auxiliar
`supabase/sql/20260806150000_cloud_workflows.sql`. Ele não inclui a migration
inicial e não deve ser executado junto com os três arquivos individuais.

O cadastro do primeiro gerente dentro do sistema será implementado em etapa
posterior. Não há, neste momento, uma tela ou endpoint de onboarding inicial.
