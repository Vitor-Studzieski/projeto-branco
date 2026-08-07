# Controle de Embalagens — Frontend

Frontend responsivo do Controle de Embalagens da Rotisseria, desenvolvido com
Next.js App Router, React e TypeScript, publicado na Vercel.

## Estrutura

```text
frontend/
├── src/
│   ├── app/                    # rotas e layout do App Router
│   ├── components/             # componentes compartilhados
│   ├── features/dashboard/     # módulo da visão geral atual
│   ├── integrations/           # integrações externas
│   ├── hooks/ contexts/         # extensões previstas
│   ├── services/ types/ utils/ # serviços e código compartilhado
│   ├── assets/                 # recursos específicos quando necessários
│   └── styles/                 # estilos globais
├── public/                     # arquivos públicos
├── tests/                      # integração e legado
├── legacy/d1-starter/          # artefatos antigos isolados, sem uso no MVP
└── next.config.ts              # configuração do Next.js
```

## Executar localmente

```bash
npm install
npm run dev
```

O frontend fica disponível em <http://localhost:3000>. Em produção, a API
Python/FastAPI será o serviço `backend` no mesmo projeto Vercel Services. O
frontend chama a API pelo caminho relativo `/api` no domínio compartilhado.

## Variáveis de ambiente

Copie `.env.example` para `.env.local` e preencha:

- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`
- `NEXT_PUBLIC_API_URL` — use `http://localhost:8000/api` no desenvolvimento
  separado ou `/api` no projeto Vercel Services

A service role do Supabase nunca deve chegar ao frontend.

O cadastro do primeiro gerente será implementado posteriormente pelo painel
autenticado. Atualmente, o frontend oferece login e os módulos operacionais para
usuários já provisionados no Supabase Auth.

## Importação do catálogo

O botão principal do gestor importa a planilha histórica no formato `.xlsx` ou
`.xls`. O leitor percorre todas as abas e reconhece o modelo que contém a linha
`CODIGO` / `PRODUTOS`, seguida pelas colunas históricas `ESTOQUE` e `PEDIDO`.

Para o cadastro do catálogo, `CODIGO` é usado como SKU e `PRODUTOS` como nome.
Quando uma linha não possui código, o frontend gera um identificador automático
estável. Produtos repetidos entre abas são consolidados; linhas históricas de
estoque e pedido são identificadas e ficam reservadas para a importação de
movimentações/contagens, não sendo enviadas ao cadastro de produto nesta etapa.

## Comandos

| Comando | Finalidade |
|---|---|
| `npm run dev` | desenvolvimento com Next.js |
| `npm run lint` | lint do frontend |
| `npm run build` | build do Next.js para Vercel |
| `npm test` | build e teste de renderização HTML |
| `npm run start` | iniciar a saída construída |

## Estado atual

`src/features/dashboard/dashboard-page.tsx` contém a visão geral com autenticação
Supabase, consulta do catálogo, cadastro de produtos para o gestor e criação de
solicitações pela API FastAPI. Os módulos `features/users`,
`features/inventory` e `features/receiving` implementam gestão de acessos,
contagem mensal e conferência de pedidos. A tela de login está em
`src/features/auth/login-page.tsx`; o `src/proxy.ts` protege as rotas e mantém
os cookies da sessão atualizados.

Os artefatos em `legacy/d1-starter/` foram isolados do código ativo e não
participam do deploy Vercel.
