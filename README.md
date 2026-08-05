# Controle de Embalagens da Rotisseria

Sistema para solicitações, estoque, contagem e compras de embalagens da Loja 1.
A stack definida é Next.js/TypeScript no frontend, Python/FastAPI no backend e
Supabase PostgreSQL/Auth/Storage.

## Estrutura

```text
.
├── backend/
│   ├── src/                      # código da API e camadas de domínio
│   ├── scripts/                 # automações específicas da API
│   └── tests/                   # unit, integration e fixtures
├── frontend/
│   ├── src/                    # código da aplicação web
│   │   ├── app/                # rotas App Router
│   │   ├── components/         # componentes compartilhados
│   │   ├── features/           # módulos de negócio da interface
│   │   ├── integrations/       # integrações externas
│   │   └── styles/             # estilos globais
│   ├── public/                 # arquivos públicos
│   ├── tests/                  # testes do frontend
│   └── legacy/d1-starter/      # artefatos opcionais preservados
├── supabase/
│   ├── migrations/
│   ├── policies/
│   ├── functions/
│   └── seed/
├── docs/
│   ├── architecture/
│   ├── api/
│   ├── database/
│   ├── setup/
│   └── deployment/
├── scripts/                    # automações compartilhadas
├── vercel.json                 # projeto Vercel único e serviços internos
└── .gitignore
```

O código da aplicação e as rotas do App Router ficam dentro de `frontend/src/`.
Frontend e API são serviços do mesmo projeto Vercel, usando um domínio único e
o mesmo Supabase Cloud. O roteamento envia `/api/*` para o FastAPI e as demais
rotas para o Next.js.

## Requisitos

- Node.js `>=22.13.0` e npm.
- Python `>=3.9`.
- Projeto Supabase Cloud para desenvolvimento e produção.

## Ambiente

```bash
cp frontend/.env.example frontend/.env.local
cp backend/.env.example backend/.env
```

Preencha as variáveis Supabase nos dois arquivos. A `SUPABASE_SERVICE_ROLE_KEY`
é exclusiva do backend e nunca pode ser exposta em `NEXT_PUBLIC_*`.

O primeiro gerente é criado pelo sistema em `/setup`. Para habilitar essa tela,
configure `INITIAL_SETUP_TOKEN` somente no ambiente do backend hospedado. Não é
necessário criar usuários manualmente no Supabase Dashboard nem manter banco,
Docker ou computador local ligados em produção.

## Desenvolvimento

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install ".[dev]"
uvicorn src.main:app --reload --port 8000
```

Health check: <http://localhost:8000/health>.

## Validação

```bash
cd frontend
npm test
npm run lint
npm run build
```

```bash
cd backend
pytest
ruff check .
```

## Supabase e deploy

As alterações do banco são migrations SQL em `supabase/migrations/`, aplicadas
no projeto Supabase Cloud pelo SQL Editor. O Supabase Cloud mantém o serviço em
produção; não é necessário manter Docker ou um computador local ligado 24 horas.

O frontend Next.js e a API Python/FastAPI serão publicados juntos em um único
projeto Vercel Services. A API será executada como uma Vercel Function Python,
conectada ao mesmo projeto Supabase Cloud; não haverá servidor separado.

## Documentação

- [Arquitetura e especificação](./docs/architecture/controle-embalagens.md)
- [API](./docs/api/README.md)
- [Banco de dados](./docs/database/README.md)
- [Configuração](./docs/setup/README.md)
- [Deploy](./docs/deployment/README.md)
