# Controle de Embalagens — Backend

API Python/FastAPI do Controle de Embalagens da Rotisseria.

## Estrutura

```text
backend/
├── src/
│   ├── api/v1/          # rotas versionadas
│   ├── core/            # configuração e fundamentos
│   ├── models/          # modelos de domínio/persistência
│   ├── schemas/         # contratos de entrada e saída
│   ├── services/        # casos de uso e regras de aplicação
│   ├── repositories/    # acesso a dados
│   ├── integrations/    # Supabase e serviços externos
│   ├── utils/           # utilitários compartilhados
│   ├── main.py          # aplicação FastAPI
│   └── index.py         # entrypoint da Vercel Function Python
├── scripts/
├── tests/unit/
├── tests/integration/
├── tests/fixtures/
└── pyproject.toml
```

## Executar localmente

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install ".[dev]"
cp .env.example .env
uvicorn src.main:app --reload --port 8000
```

Preencha as variáveis Supabase no `.env`. A `SUPABASE_SERVICE_ROLE_KEY` é
reservada para operações administrativas no servidor. Para habilitar a criação
do primeiro gerente pela tela do sistema, configure também
`INITIAL_SETUP_TOKEN`; esse segredo nunca deve ir para o frontend.

O cliente administrativo está em `src/integrations/supabase/client.py` e é
criado sob demanda por `get_supabase_admin_client()`. A criação tardia mantém
o health check e os testes unitários independentes de uma conexão real.

Health check: <http://localhost:8000/health>.
Documentação OpenAPI: <http://localhost:8000/docs>.

## Comandos

```bash
pytest
ruff check .
```

## Onboarding inicial

Com a migration inicial aplicada no Supabase Cloud e `INITIAL_SETUP_TOKEN`
configurado no backend, abra `/setup` no frontend. O formulário chama
`POST /api/v1/onboarding/bootstrap`, e o backend cria o usuário no Supabase
Auth, a loja, o perfil e o vínculo do gerente no banco Cloud. A operação só é
aceita enquanto não existir perfil em `public.users`.

Não crie o usuário manualmente no Supabase Dashboard e não execute SQL local
para fazer o vínculo.

## Deploy na Vercel

O backend é o serviço `backend` do projeto Vercel Services definido no
`vercel.json` da raiz do repositório. A configuração usa `backend/` como raiz,
detecta `src/index.py` e publica a instância FastAPI como uma Function Python.
O frontend e a API compartilham o mesmo domínio; as rotas da API continuam em
`/api/v1`.

No ambiente Production, configure os secrets `SUPABASE_URL`,
`SUPABASE_SERVICE_ROLE_KEY`, `FRONTEND_ORIGIN` e `INITIAL_SETUP_TOKEN` no
projeto Vercel. Nunca coloque esses valores em `NEXT_PUBLIC_*`.

## Estado atual

A API possui `GET /health`, o catálogo autenticado em `/api/v1/products` e a
primeira fatia de solicitações em `/api/v1/requisitions`. O cadastro de produto
é restrito ao papel `manager`, enquanto a consulta respeita a loja vinculada ao
usuário. O schema Supabase, a RPC transacional e o cliente de integração já
estão preparados; decisões, compras, recebimento e previsão serão implementados
incrementalmente sobre essa base.
