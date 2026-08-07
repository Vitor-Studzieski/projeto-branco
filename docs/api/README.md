# API

A documentação OpenAPI é gerada pelo FastAPI. A primeira fatia funcional da
API está disponível em `/api/v1`.

## Endpoints disponíveis

| Método | Rota | Uso | Autenticação |
|---|---|---|---|
| `GET` | `/health` | Verificar disponibilidade da API | Não |
| `GET` | `/api/v1/products?store_id={id}` | Listar produtos ativos da loja | Bearer token |
| `POST` | `/api/v1/products` | Cadastrar produto no catálogo | Bearer token de gestor |
| `GET` | `/api/v1/requisitions` | Listar solicitações visíveis conforme o perfil e a loja | Bearer token |
| `POST` | `/api/v1/requisitions` | Criar solicitação com itens | Bearer token |
| `POST` | `/api/v1/requisitions/{id}/send` | Enviar um rascunho para análise | Bearer token |
| `POST` | `/api/v1/requisitions/{id}/decision` | Aprovar, aprovar parcialmente ou rejeitar | Bearer token de gestor |
| `GET` | `/api/v1/users?store_id={id}` | Listar equipe da loja | Bearer token de gestor |
| `POST` | `/api/v1/users` | Criar Auth, perfil e papel do usuário | Bearer token de gestor |
| `PATCH` | `/api/v1/users/{id}?store_id={id}` | Atualizar nome, papel ou situação | Bearer token de gestor |
| `GET` | `/api/v1/inventory-counts/current?store_id={id}` | Obter contagem mensal aberta | Bearer token de cozinha/gestor |
| `POST` | `/api/v1/inventory-counts` | Abrir contagem do mês | Bearer token de cozinha/gestor |
| `PATCH` | `/api/v1/inventory-counts/{id}/items/{product_id}` | Salvar quantidade contada | Bearer token de cozinha/gestor |
| `POST` | `/api/v1/inventory-counts/{id}/close` | Fechar e ajustar saldo | Bearer token de cozinha/gestor |
| `GET` | `/api/v1/receiving/orders?store_id={id}` | Listar pedidos aguardando entrega | Bearer token de recebimento/gestor |
| `POST` | `/api/v1/receiving/receipts` | Conferir recebimento e lançar aceitas | Bearer token de recebimento/gestor |
| `GET` | `/api/v1/purchase-orders?store_id={id}` | Listar pedidos da loja | Bearer token de membro |
| `POST` | `/api/v1/purchase-orders` | Criar pedido em rascunho | Bearer token de gestor |
| `POST` | `/api/v1/purchase-orders/{id}/confirm` | Liberar pedido para recebimento | Bearer token de gestor |

O `POST /api/v1/requisitions` recebe:

```json
{
  "store_id": "00000000-0000-0000-0000-000000000000",
  "priority": "normal",
  "notes": "Reposição para o fim de semana",
  "items": [
    {
      "product_id": "00000000-0000-0000-0000-000000000000",
      "requested_units": 100,
      "notes": "Preferir a opção padrão"
    }
  ]
}
```

A criação chama a RPC transacional `public.create_requisition`, criada na
migration inicial. Ela valida membership do usuário na loja, produto ativo,
quantidades positivas e itens sem duplicidade antes de gravar a solicitação.

O catálogo usa o backend para preservar autorização de negócio. Qualquer
usuário membro pode consultar os produtos ativos da própria loja; somente o
papel `manager` pode cadastrar novos produtos. O SKU é normalizado em letras
maiúsculas e não pode se repetir na mesma loja.

O frontend também oferece ao gestor a importação do modelo histórico de
planilha (`.xlsx` ou `.xls`). A leitura percorre todas as abas que possuem a
linha `CODIGO` / `PRODUTOS` e usa `POST /api/v1/products` para cadastrar cada
produto único. As colunas históricas `ESTOQUE` e `PEDIDO` são reconhecidas, mas
não alteram o catálogo nesta etapa; a importação de contagens e movimentações
será tratada no fluxo de estoque. O frontend limita cada importação a 500
produtos únicos, consolida repetições entre abas e gera um código automático
para linhas sem código.

O endpoint de decisão exige todos os itens da solicitação. A API calcula o
status final (`approved`, `partially_approved` ou `rejected`) e a RPC
`public.decide_requisition` grava a decisão, seus itens e a transição da
solicitação em uma única operação transacional.

O cadastro de equipe usa a API administrativa do Supabase Auth no backend. A
senha inicial nunca é persistida em `public.users`; somente o Auth recebe a
senha. Se a gravação do perfil ou do papel falhar, o backend remove o usuário
Auth recém-criado. Um gestor não pode desativar ou rebaixar o último gestor
ativo da loja.

Na contagem, cada produto ativo recebe um item e um `counted_at` no momento do
lançamento. O fechamento bloqueia itens sem lançamento e grava a diferença
entre a quantidade física e o saldo calculado como movimento de origem
`inventory_count`.

No recebimento, somente `accepted_units` gera entrada de estoque. Avarias ficam
registradas em `receipt_items`; o pedido passa para `partially_received`,
`received` ou `closed_with_divergence` conforme a conferência.

O pedido é criado em `draft` com `ordered_units` calculado no servidor a partir
de `ordered_packages × units_per_package` e do preço vigente da opção de
embalagem. A confirmação muda o pedido para `awaiting_delivery`, tornando-o
visível no módulo de recebimento. O vínculo opcional com a solicitação ou com a
decisão do gestor é mantido em `purchase_order_item_sources`.

## Segurança

- O token deve ser enviado como `Authorization: Bearer <access_token>`.
- O backend valida o token através do Supabase Auth.
- A service role é utilizada somente pelo backend para executar a operação
  transacional; o usuário continua sendo enviado explicitamente à regra de
  domínio e à RPC.
- O frontend não recebe a chave de service role.

O Swagger pode ser acessado em `http://localhost:8000/docs` durante o
desenvolvimento.

O frontend obtém o access token da sessão Supabase no navegador e o encaminha
como `Authorization: Bearer` para a API. A sessão é mantida por cookies através
de `@supabase/ssr`; nenhuma chave privada é utilizada no cliente.
