# API

A documentação OpenAPI é gerada pelo FastAPI. A primeira fatia funcional da
API está disponível em `/api/v1`.

## Endpoints disponíveis

| Método | Rota | Uso | Autenticação |
|---|---|---|---|
| `GET` | `/health` | Verificar disponibilidade da API | Não |
| `POST` | `/api/v1/onboarding/bootstrap` | Criar o primeiro gerente, loja e vínculos no Supabase Cloud | Token inicial do servidor |
| `GET` | `/api/v1/products?store_id={id}` | Listar produtos ativos da loja | Bearer token |
| `POST` | `/api/v1/products` | Cadastrar produto no catálogo | Bearer token de gestor |
| `GET` | `/api/v1/requisitions` | Listar solicitações visíveis conforme o perfil e a loja | Bearer token |
| `POST` | `/api/v1/requisitions` | Criar solicitação com itens | Bearer token |
| `POST` | `/api/v1/requisitions/{id}/send` | Enviar um rascunho para análise | Bearer token |
| `POST` | `/api/v1/requisitions/{id}/decision` | Aprovar, aprovar parcialmente ou rejeitar | Bearer token de gestor |

O onboarding inicial é chamado pela tela `/setup`. Ele exige o header
`X-Initial-Setup-Token`, comparado no backend com `INITIAL_SETUP_TOKEN`, e só
funciona enquanto não existir usuário em `public.users`. O backend cria o
usuário no Supabase Auth e os registros de aplicação usando a service role; a
chave nunca chega ao navegador. Depois da primeira execução, a rota fica
indisponível para novo cadastro.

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

O endpoint de decisão exige todos os itens da solicitação. A API calcula o
status final (`approved`, `partially_approved` ou `rejected`) e a RPC
`public.decide_requisition` grava a decisão, seus itens e a transição da
solicitação em uma única operação transacional.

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
