# Deploy

Frontend e API serão publicados na Vercel como dois projetos da mesma conta.
A arquitetura de produção é:

```text
Usuário → Frontend Next.js na Vercel → API FastAPI Python na Vercel → Supabase Cloud
```

Não existe banco local, container local permanente ou necessidade de manter um
computador pessoal ligado. A Vercel executa a API como uma Function Python. O
projeto Vercel do backend recebe `SUPABASE_URL`,
`SUPABASE_SERVICE_ROLE_KEY` e `INITIAL_SETUP_TOKEN` como secrets; o frontend
recebe apenas as variáveis públicas `NEXT_PUBLIC_*` e a URL da API.

## Projetos Vercel

| Projeto | Diretório raiz | Função |
|---|---|---|
| Frontend | `frontend/` | Next.js App Router |
| Backend | `backend/` | FastAPI em Vercel Python Runtime |

O backend expõe a mesma API FastAPI em `/api/v1`. A Vercel reconhece o
entrypoint `backend/src/index.py`, que exporta a instância `app`.

## Conexão com GitHub

O repositório oficial do projeto é
`https://github.com/Vitor-Studzieski/projeto-branco.git`. Ao importá-lo na
Vercel, crie dois projetos usando o mesmo repositório:

1. Projeto `controle-embalagens-frontend`: Root Directory `frontend/` e
   framework Next.js.
2. Projeto `controle-embalagens-api`: Root Directory `backend/` e runtime
   Python/FastAPI.

Cada push na branch de produção deverá gerar os dois deploys. O GitHub precisa
estar autorizado na conta Vercel e o repositório precisa estar acessível à
integração GitHub instalada na conta.

## Primeiro acesso

Depois de aplicar a migration inicial no projeto Supabase Cloud e publicar o
frontend e a API:

1. Configure `INITIAL_SETUP_TOKEN` no serviço que hospeda a API.
2. Acesse `/setup` pelo domínio do frontend.
3. Crie o primeiro gerente pelo formulário.
4. Após a conclusão, a rota de bootstrap não aceitará novo cadastro.

O usuário é criado pelo backend através da API administrativa do Supabase; não
é necessário cadastrar o usuário manualmente no Dashboard.
