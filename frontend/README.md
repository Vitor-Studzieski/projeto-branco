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

O botão principal do gestor abre a importação de planilhas `.xlsx`, `.xls` ou
`.csv`. A primeira linha deve conter `SKU` e `Nome`; também podem ser usadas as
colunas opcionais `Prazo de entrega` e `Cobertura de segurança`, ambas em dias.

O navegador lê o arquivo localmente, mostra uma pré-visualização e ignora linhas
inválidas ou SKUs já cadastrados. Até 500 produtos podem ser importados por vez;
cada produto válido é enviado ao endpoint autenticado de catálogo.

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
