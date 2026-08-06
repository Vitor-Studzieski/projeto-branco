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
INITIAL_SETUP_TOKEN=<token-secreto-do-primeiro-acesso>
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
`INITIAL_SETUP_TOKEN` também é exclusivo do backend: ele protege a criação
única do primeiro gerente e nunca deve ser colocado em uma variável
`NEXT_PUBLIC_*`.

## Primeira configuração do banco Cloud

1. Abra o projeto Supabase Cloud no Dashboard.
2. Acesse **SQL Editor**.
3. Execute o conteúdo de
   `supabase/migrations/20260805003941_initial_schema.sql`.
4. Execute também o conteúdo de
   `supabase/migrations/20260806120000_manager_decisions.sql`.
5. Confirme as tabelas, grants, policies e a função de decisão no Dashboard.
6. No único projeto Vercel Services, configure `INITIAL_SETUP_TOKEN` como
   secret do ambiente do backend.
7. No único projeto Vercel Services, configure `NEXT_PUBLIC_API_URL=/api` e
   `INITIAL_SETUP_TOKEN` nos ambientes corretos.
8. Abra `/setup` pelo domínio único e crie o primeiro gerente pelo formulário do
   sistema. O backend criará o usuário no Supabase Auth e todos os vínculos
   necessários no banco Cloud.

Não crie esse usuário manualmente em **Authentication → Users** nem execute SQL
manual para vinculá-lo. O roteiro completo está em
[onboarding inicial](../../supabase/seed/README.md).
