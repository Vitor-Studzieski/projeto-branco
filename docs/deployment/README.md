# Deploy

Frontend e API serão publicados em um único projeto Vercel Services, com um
domínio compartilhado. O banco, autenticação e Storage continuam no Supabase
Cloud.

```text
Usuário → Projeto Vercel Services
           ├── /       → serviço frontend (Next.js)
           └── /api/*  → serviço backend (FastAPI/Python)
                              ↓
                         Supabase Cloud
```

Não existe banco local, container permanente ou necessidade de manter um
computador pessoal ligado. A Vercel executa o Next.js e a API dentro do mesmo
projeto; o backend roda como Function Python.

## Projeto Vercel único

O repositório oficial é
`https://github.com/Vitor-Studzieski/projeto-branco.git`. Importe esse
repositório uma única vez na Vercel, usando a branch `main` e a configuração
`vercel.json` existente na raiz.

O arquivo raiz define dois serviços internos:

| Serviço | Diretório | Tecnologia | Rotas |
|---|---|---|---|
| `frontend` | `frontend/` | Next.js App Router | todas as rotas não iniciadas por `/api` |
| `backend` | `backend/` | FastAPI/Python | `/health` e `/api/*`, incluindo `/api/v1` |

No painel da Vercel, o framework do projeto deve ser **Services**. Esse
recurso pode exigir habilitação ou solicitação de acesso na conta, pois a
documentação oficial o identifica como beta/Private Beta. Consulte
<https://vercel.com/docs/services> antes de criar o projeto.

Não configure `frontend/` ou `backend/` como Root Directory do projeto inteiro:
esses diretórios são as raízes dos serviços internos definidos no arquivo
raiz.

## Variáveis de ambiente

Configure as variáveis no projeto Vercel, nos ambientes Preview e Production
conforme a necessidade:

```dotenv
# Backend — somente servidor
APP_ENV=production
API_PUBLIC_URL=https://<dominio-do-projeto-vercel>
FRONTEND_ORIGIN=https://<dominio-do-projeto-vercel>
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_PUBLISHABLE_KEY=<publishable-key>
SUPABASE_SERVICE_ROLE_KEY=<service-role-key>
INITIAL_SETUP_TOKEN=<token-secreto-do-primeiro-acesso>

# Frontend — valores públicos
NEXT_PUBLIC_SUPABASE_URL=https://<project-ref>.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=<publishable-key>
NEXT_PUBLIC_API_URL=/api
```

`SUPABASE_SERVICE_ROLE_KEY` e `INITIAL_SETUP_TOKEN` nunca devem ser enviados
ao frontend, versionados no GitHub ou colocados em variáveis `NEXT_PUBLIC_*`.
O frontend usa `/api` para chamar o backend no mesmo domínio, evitando uma
segunda URL pública e configuração de CORS entre projetos.

## Primeiro acesso

Depois de aplicar a migration inicial no projeto Supabase Cloud e publicar o
projeto Vercel:

1. Configure `INITIAL_SETUP_TOKEN` no projeto Vercel.
2. Acesse `/setup` pelo domínio único da aplicação.
3. Crie o primeiro gerente pelo formulário.
4. Após a conclusão, a rota de bootstrap não aceitará novo cadastro.

O usuário é criado pelo backend através da API administrativa do Supabase; não
é necessário cadastrá-lo manualmente no Dashboard.

## Fluxo de publicação

1. Faça push na branch `main` do GitHub.
2. A Vercel cria um deploy do projeto único e constrói os dois serviços.
3. Valide `/health`, `/login`, `/setup` e o fluxo autenticado.
4. Em caso de falha, consulte os logs do deploy e faça rollback pela Vercel.

O guia oficial de configuração de múltiplos serviços no mesmo projeto está em
<https://vercel.com/kb/guide/vercel-services>.
