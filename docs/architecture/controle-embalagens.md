# Documentação Técnica para Desenvolvimento  
## Sistema de Controle de Estoque e Compras de Embalagens da Rotisseria

**Status:** Pronta para desenvolvimento do MVP  
**Versão:** 1.2.0
**Data:** 04/08/2026  
**Escopo atual:** Loja 1 — cozinha/rotisseria, gestor/comprador e time de recebimento  

> **Decisões de implementação:** frontend Next.js, API Python/FastAPI integrada no mesmo projeto de aplicação e Supabase como plataforma de PostgreSQL, Auth e Storage. O estoque será mantido por movimentações imutáveis em **unidades**; caixas são apenas a forma de compra. Previsões do MVP serão calculadas no backend Python.

> **Implementado nesta versão:** onboarding do primeiro gerente, cadastro e
> gestão de usuários por papel, contagem mensal com fechamento transacional e
> conferência de recebimento com entrada das unidades aceitas no estoque. As
> migrations correspondentes ficam em `supabase/migrations/` e precisam ser
> executadas no SQL Editor do Supabase Cloud.

---

## Sumário

1. [Documento de Requisitos do Produto — PRD](#1-documento-de-requisitos-do-produto--prd)  
2. [Design de Experiência do Usuário — UX](#2-design-de-experiência-do-usuário--ux)  
3. [Documento de Arquitetura de Software — SAD](#3-documento-de-arquitetura-de-software--sad)  
4. [Documento de Design Técnico — TDD](#4-documento-de-design-técnico--tdd)  
5. [Especificação de API](#5-especificação-de-api)  
6. [Estratégia de Qualidade — QA](#6-estratégia-de-qualidade--qa)  
7. [Premissas, riscos e decisões do MVP](#7-premissas-riscos-e-decisões-do-mvp)  
8. [Sequência de desenvolvimento](#8-sequência-de-desenvolvimento)  

---

# 1. Documento de Requisitos do Produto — PRD

## 1.1 Visão geral

O sistema tem como objetivo substituir o processo informal de solicitação de embalagens feito atualmente por WhatsApp por um fluxo digital, rastreável e orientado por dados.

A responsável pela cozinha utilizará uma **PWA** para solicitar embalagens ao gestor/comprador. A mesma aplicação também poderá ser usada para enviar a contagem física mensal de todos os produtos.

O gestor/comprador utilizará um painel web no computador para receber solicitações, analisar estoque, consumo histórico, previsão futura, sugestão de compra, custos e pedidos pendentes antes de tomar a decisão final.

O time de recebimento da Loja 1 terá acesso restrito para confirmar entregas, registrar divergências e atualizar o estoque somente após o recebimento efetivo.

## 1.2 Objetivos de negócio

- Substituir solicitações realizadas por WhatsApp por um fluxo oficial dentro do sistema.
- Centralizar solicitações, compras, recebimentos, contagens e previsões.
- Melhorar o controle de estoque das embalagens da rotisseria.
- Reduzir compras emergenciais.
- Reduzir risco de falta de embalagens.
- Evitar excesso de estoque e gastos desnecessários.
- Aumentar a previsibilidade dos gastos com compras.
- Apoiar o gestor com recomendação automática, mantendo a decisão final humana.
- Criar histórico suficiente para evolução futura da análise preditiva.
- Comparar previsão, solicitação, decisão, compra, recebimento e consumo real.

## 1.3 Problema atual

O processo atual apresenta limitações típicas de comunicação informal:

- pedidos dispersos em conversas de WhatsApp;
- ausência de rastreabilidade;
- dificuldade para comparar pedidos e compras anteriores;
- baixa visibilidade do estoque;
- dependência da memória e experiência do gestor;
- dificuldade para medir o consumo;
- risco de comprar além ou abaixo da necessidade;
- pouca previsibilidade de gastos.

## 1.4 Solução proposta

O sistema será composto por três experiências principais:

1. **PWA da cozinha**
   - Criar solicitações.
   - Selecionar produtos.
   - Informar observações e urgência.
   - Acompanhar status.
   - Realizar a contagem física mensal.

2. **Painel web do gestor/comprador**
   - Receber solicitações.
   - Consultar estoque, histórico e previsões.
   - Visualizar sugestão automática de compra.
   - Ajustar, aprovar ou rejeitar.
   - Registrar compras e acompanhar gastos.

3. **Interface restrita do recebimento**
   - Consultar pedidos aguardando entrega.
   - Confirmar recebimento integral ou parcial.
   - Registrar divergências.
   - Atualizar o estoque após conferência.

## 1.5 Indicadores de sucesso

| Indicador | Definição | Meta inicial sugerida |
|---|---|---|
| Pedidos fora do sistema | Percentual de solicitações ainda feitas por WhatsApp | Menor que 10% após estabilização |
| Compras emergenciais | Compras feitas fora do ciclo normal por risco de falta | Redução progressiva mensal |
| Ruptura de embalagens | Ocorrências de falta de embalagem | Tendência de redução |
| Excesso de estoque | Quantidade acima da cobertura planejada | Redução progressiva |
| Precisão da previsão | Diferença entre consumo previsto e real | Monitorada por MAE/WAPE |
| Tempo de análise | Tempo entre solicitação e decisão do gestor | Redução após implantação |
| Divergência no recebimento | Pedidos com diferença entre comprado e recebido | Monitoramento mensal |
| Aderência à contagem | Contagens mensais concluídas na data prevista | 100% |
| Economia potencial | Diferença entre compra otimizada e compra sem recomendação | Monitoramento trimestral |

## 1.6 Requisitos funcionais

| ID | Requisito | Descrição | Perfil | Prioridade | Critério de aceite |
|---|---|---|---|---|---|
| RF-001 | Autenticação | Permitir acesso seguro aos usuários | Todos | Alta | Usuário autenticado acessa apenas suas funções |
| RF-002 | Controle por perfil | Restringir funcionalidades por papel | Todos | Alta | Cozinha, gestor e recebimento visualizam menus distintos |
| RF-003 | Criar solicitação | Permitir que a cozinha crie uma solicitação | Cozinha | Alta | Solicitação salva com itens, observações e status |
| RF-004 | Enviar solicitação | Permitir envio ao gestor | Cozinha | Alta | Solicitação passa de rascunho para enviada |
| RF-005 | Acompanhar status | Exibir o andamento da solicitação | Cozinha | Alta | Usuária visualiza status e decisão |
| RF-006 | Registrar urgência | Permitir marcar solicitação urgente | Cozinha | Média | Gestor visualiza destaque de urgência |
| RF-007 | Contagem mensal | Registrar todos os produtos em uma única contagem | Cozinha | Alta | Fechamento bloqueado se houver item obrigatório sem valor |
| RF-008 | Calcular consumo | Calcular consumo do período | Sistema | Alta | Fórmula usa estoque anterior, recebimentos e estoque atual |
| RF-009 | Prever consumo | Estimar consumo futuro por produto | Sistema | Alta | Previsão registrada com método e horizonte |
| RF-010 | Sugerir compra | Calcular necessidade líquida | Sistema | Alta | Sugestão considera estoque, previsão, segurança e pendências |
| RF-011 | Otimizar caixas | Combinar caixas de diferentes quantidades | Sistema | Alta | Sugestão atende à necessidade com custo/sobra controlados |
| RF-012 | Decisão do gestor | Aprovar, ajustar ou rejeitar | Gestor | Alta | Decisão e justificativa ficam registradas |
| RF-013 | Registrar pedido | Criar pedido ao fornecedor | Gestor | Alta | Pedido possui itens, valores, prazo e status |
| RF-014 | Acompanhar gastos | Exibir valores planejados e realizados | Gestor | Média | Valores por pedido e período podem ser consultados |
| RF-015 | Confirmar recebimento | Registrar entrada integral ou parcial | Recebimento | Alta | Estoque é atualizado apenas após confirmação |
| RF-016 | Registrar divergência | Informar diferença, dano ou item incorreto | Recebimento | Alta | Divergência vinculada ao pedido e auditada |
| RF-017 | Histórico | Consultar solicitações, pedidos e contagens | Gestor | Alta | Dados filtráveis por período, produto e status |
| RF-018 | Auditoria | Registrar alterações relevantes | Sistema | Alta | Usuário, data, ação e valores anterior/novo são armazenados |

## 1.7 Requisitos não funcionais

| ID | Requisito | Descrição |
|---|---|---|
| RNF-001 | Segurança | Aplicar autenticação, autorização e menor privilégio |
| RNF-002 | Responsividade | PWA deve funcionar adequadamente em celular e tablet |
| RNF-003 | Desempenho | Operações comuns devem responder em até 2 segundos em condições normais |
| RNF-004 | Auditabilidade | Toda alteração crítica deve gerar log |
| RNF-005 | Disponibilidade | O sistema deve suportar uso operacional contínuo em horário comercial |
| RNF-006 | Integridade | Estados inválidos e duplicidades devem ser bloqueados |
| RNF-007 | Observabilidade | Erros, latência e falhas de tarefas devem ser monitorados |
| RNF-008 | Backup | Banco de dados deve possuir rotina automática de backup |
| RNF-009 | Escalabilidade | Arquitetura deve permitir múltiplas lojas futuramente |
| RNF-010 | Acessibilidade | Interface deve seguir boas práticas de contraste, foco e navegação |
| RNF-011 | Manutenibilidade | Código modular, tipado e coberto por testes |
| RNF-012 | Privacidade | Expor apenas dados necessários a cada perfil |

## 1.8 Histórias de usuário

### US-001 — Criar solicitação

**Como** responsável pela cozinha,  
**quero** selecionar embalagens e enviar uma solicitação,  
**para** substituir o pedido feito por WhatsApp.

**Critérios de aceitação**

```gherkin
Dado que a usuária esteja autenticada
Quando selecionar pelo menos um produto e enviar a solicitação
Então o sistema deve registrar a solicitação com status "enviada"
E disponibilizá-la no painel do gestor
```

### US-002 — Realizar contagem mensal

**Como** responsável pela cozinha,  
**quero** informar a quantidade física de todos os produtos,  
**para** atualizar o controle de estoque e compras.

```gherkin
Dado que exista uma contagem mensal aberta
Quando todos os produtos obrigatórios forem preenchidos
Então a usuária poderá concluir a contagem
E o sistema calculará o consumo do período
```

### US-003 — Analisar solicitação

**Como** gestor/comprador,  
**quero** comparar a solicitação com estoque, previsão e custos,  
**para** decidir quanto comprar.

```gherkin
Dado que exista uma solicitação enviada
Quando o gestor acessar os detalhes
Então o sistema deve mostrar estoque, consumo, previsão, pedidos pendentes e sugestão
```

### US-004 — Alterar recomendação

**Como** gestor/comprador,  
**quero** alterar a quantidade sugerida,  
**para** aplicar minha experiência operacional.

```gherkin
Dado que o sistema tenha gerado uma sugestão
Quando o gestor informar uma quantidade diferente
Então o sistema deve exigir ou permitir justificativa conforme regra configurada
E registrar a decisão para auditoria
```

### US-005 — Confirmar recebimento

**Como** integrante do time de recebimento,  
**quero** confirmar a quantidade recebida,  
**para** atualizar corretamente o estoque.

```gherkin
Dado que exista um pedido aguardando entrega
Quando o recebimento for confirmado
Então o estoque deve ser incrementado pela quantidade efetivamente recebida
E não pela quantidade originalmente pedida
```

## 1.9 Escopo do MVP

- Autenticação e perfis.
- PWA para solicitações da cozinha.
- Acompanhamento de status.
- Contagem física mensal.
- Cadastro de produtos e opções de caixa.
- Painel do gestor.
- Cálculo do consumo mensal.
- Previsão estatística inicial.
- Sugestão de compra.
- Registro da decisão do gestor.
- Pedido ao fornecedor.
- Interface de recebimento.
- Histórico e auditoria.
- Indicadores básicos de gastos.

## 1.10 Fora de escopo inicial

- Registro de cada retirada durante o mês.
- Estoque físico em tempo real.
- Integração com WhatsApp.
- Integração com vendas ou produção.
- Compra automática junto ao fornecedor.
- Múltiplos fornecedores.
- Múltiplas lojas operando de forma independente.
- Aplicativos nativos Android/iOS.
- Leitura obrigatória por QR Code ou código de barras.
- Machine learning avançado sem histórico suficiente.
- Controle financeiro contábil completo.

---

# 2. Design de Experiência do Usuário — UX

## 2.1 Personas

### Persona 1 — Responsável pela cozinha

| Item | Descrição |
|---|---|
| Objetivo | Solicitar embalagens de forma rápida e acompanhar o atendimento |
| Dispositivo | Celular ou tablet |
| Contexto | Ambiente operacional, com pouco tempo disponível |
| Dor atual | Dependência do WhatsApp e falta de retorno estruturado |
| Necessidade | Fluxo curto, campos simples e confirmação clara |
| Risco de erro | Selecionar produto errado ou esquecer item |
| Funcionalidades | Solicitação, urgência, histórico e contagem mensal |

### Persona 2 — Gestor/comprador

| Item | Descrição |
|---|---|
| Objetivo | Comprar a quantidade adequada com menor risco e custo |
| Dispositivo | Computador |
| Contexto | Análise de múltiplos itens, histórico e orçamento |
| Dor atual | Decisão baseada em informações dispersas |
| Necessidade | Visão consolidada, justificativas e rastreabilidade |
| Risco de erro | Comprar em excesso ou desconsiderar pedido pendente |
| Funcionalidades | Análise, previsão, aprovação, compra e gastos |

### Persona 3 — Time de recebimento

| Item | Descrição |
|---|---|
| Objetivo | Confirmar o que realmente chegou |
| Dispositivo | Computador, tablet ou celular |
| Contexto | Operação de conferência |
| Dor atual | Divergências não registradas de forma estruturada |
| Necessidade | Tela simples e focada em pedidos pendentes |
| Funcionalidades | Recebimento integral, parcial e divergência |

## 2.2 Jornada principal da cozinha

```mermaid
flowchart TD
    A[Acessar PWA] --> B[Autenticar]
    B --> C[Nova solicitação]
    C --> D[Selecionar produtos]
    D --> E[Informar observação e urgência]
    E --> F[Revisar solicitação]
    F --> G[Enviar ao gestor]
    G --> H[Receber confirmação]
    H --> I[Acompanhar status]
```

## 2.3 Jornada do gestor

```mermaid
flowchart TD
    A[Receber solicitação] --> B[Abrir detalhes]
    B --> C[Consultar última contagem]
    C --> D[Consultar consumo histórico]
    D --> E[Consultar previsão futura]
    E --> F[Ver sugestão de compra]
    F --> G{Decisão}
    G -->|Aprovar| H[Gerar pedido]
    G -->|Alterar| I[Informar quantidade e justificativa]
    G -->|Rejeitar| J[Registrar motivo]
    I --> H
    H --> K[Acompanhar entrega]
```

## 2.4 Jornada da contagem mensal

```mermaid
flowchart TD
    A[Abrir contagem do mês] --> B[Preencher todos os produtos]
    B --> C[Salvar progresso]
    C --> D{Todos preenchidos?}
    D -->|Não| B
    D -->|Sim| E[Revisar]
    E --> F[Concluir contagem]
    F --> G[Calcular consumo]
    G --> H[Atualizar previsões]
```

## 2.5 Princípios de UX

- A função principal da PWA deve ser **Fazer pedido**.
- A contagem mensal deve ser acessível, mas não ocupar o foco principal.
- A cozinha não deve precisar interpretar modelos preditivos.
- O gestor deve visualizar os dados que justificam a recomendação.
- Toda ação crítica deve possuir confirmação.
- Estados e status devem ser apresentados com texto, não apenas cor.
- O sistema deve diferenciar claramente:
  - solicitação;
  - recomendação;
  - decisão;
  - pedido ao fornecedor;
  - recebimento;
  - consumo.

---

# 3. Documento de Arquitetura de Software — SAD

## 3.1 Stack tecnológica definida

| Camada | Tecnologia definida | Justificativa |
|---|---|---|
| Frontend PWA | Next.js (App Router) + React + TypeScript | Aplicação responsiva, tipada e com suporte a PWA |
| Painel web | Next.js (mesma aplicação) | Reuso de componentes e base única |
| Backend | Python + FastAPI | API tipada, documentação OpenAPI automática e regras de domínio isoladas |
| Acesso ao backend | Python + `supabase-py` | Cliente oficial para Auth, Data API e RPC |
| Banco | Supabase PostgreSQL | Integridade relacional, transações, índices e RLS |
| Autenticação | Supabase Auth | Login, sessão, refresh token e recuperação futura sem implementar credenciais próprias |
| Processamento preditivo | Python no backend | Média móvel ponderada, suficiente para o MVP e simples de auditar |
| Tarefas agendadas | Cron do ambiente acionando comando Python interno | Atualização diária de previsões e alertas |
| Deploy | Um projeto Vercel Services com serviços Next.js e FastAPI; Supabase gerencia banco/Auth/Storage | Um domínio e uma publicação para a aplicação inteira, com secrets de servidor protegidos |
| Observabilidade | Logs estruturados | Sentry permanece como possibilidade futura, ainda não configurada |

### Convenções obrigatórias

- A aplicação usa **Next.js App Router** somente no frontend. O frontend autentica com `@supabase/ssr` e os fluxos de negócio passam pela API FastAPI versionada em `/api/v1`.
- A API é organizada em rotas, schemas Pydantic, casos de uso, cliente `supabase-py` e módulos de domínio. O token do usuário é encaminhado para que Auth e RLS preservem a autorização.
- Operações críticas que alteram várias tabelas são implementadas como funções/RPC transacionais no PostgreSQL, chamadas pelo caso de uso Python; não há escrita parcial de estoque.
- Migrations são SQL versionadas no repositório e aplicadas diretamente no
  Supabase Cloud pelo SQL Editor. Toda tabela do schema exposto possui RLS,
  políticas por perfil/loja e grants mínimos.

## 3.2 Arquitetura de alto nível

```mermaid
flowchart LR
    C[PWA Cozinha] --> API[Backend/API]
    G[Painel Gestor] --> API
    R[Interface Recebimento] --> API

    API --> AUTH[Supabase Auth]
    API --> DB[(Supabase PostgreSQL + RLS)]
    API --> AUDIT[Auditoria]
    API --> NOTIF[Notificações]

    SCHED[Agendador] --> PRED[Previsão Python]
    PRED --> DB
    PRED --> REC[Motor de Recomendação]
    REC --> DB
```

## 3.3 Estilo arquitetural

### Recomendação

Adotar inicialmente um **monólito modular**, organizado por domínio, com separação clara entre:

- apresentação;
- aplicação;
- domínio;
- infraestrutura;
- persistência.

### Motivos

- menor custo operacional;
- implantação simples;
- equipe reduzida;
- domínio ainda em refinamento;
- possibilidade de extrair o serviço preditivo futuramente.

### Evolução futura

Um serviço de previsão poderá ser separado quando:

- o volume de dados crescer;
- os modelos exigirem processamento independente;
- houver múltiplas lojas;
- houver necessidade de escalabilidade isolada.

## 3.4 Segurança

- Autenticação por e-mail e senha via Supabase Auth; a aplicação não armazena `password_hash`. SSO fica fora do MVP.
- Validação de permissão no backend.
- Autorização por perfil e loja em toda consulta e mutação, aplicada no caso de uso e nas políticas RLS.
- Logs de auditoria imutáveis.
- Segredos apenas em variáveis de ambiente.
- Rate limiting nas rotas críticas.
- CORS limitado à origem do frontend. Quando a sessão for transportada por cookie SSR, a integração segue o fluxo PKCE e as proteções de origem recomendadas pelo Supabase.
- Proteção contra injeção e validação de payload.
- Sessões com expiração.
- Backup automático.
- Revisão periódica de permissões.
- Princípio do menor privilégio.

### Acesso ao Supabase

- O frontend usa somente a chave publicável/anon e nunca recebe a `service_role`.
- A API usa o token do usuário para operações normais; a `service_role`, quando indispensável para job interno, fica apenas em variável de ambiente do servidor e nunca é exposta ao cliente.
- Toda tabela em `public` tem RLS habilitado e políticas específicas com `TO authenticated`; `auth.uid()` e `user_store_roles` determinam loja e perfil.
- Para evitar recursão nas políticas de `user_store_roles`, a autorização reutilizável será uma função `private.has_store_role(...)` em schema não exposto, com validação de `auth.uid()`, `search_path` fixo e execução somente para o fluxo autorizado. Funções privilegiadas são evitadas quando RLS invoker é suficiente.
- Fechamentos, recebimentos e confirmações usam RPC transacional e idempotência no PostgreSQL.

### Matriz de acesso do MVP

| Perfil | Pode criar/alterar | Pode consultar | Não pode |
|---|---|---|---|
| Cozinha | Próprias solicitações em rascunho; itens da contagem aberta | Próprias solicitações, catálogo e contagem aberta | Decidir, criar pedido, receber, ajustar saldo ou consultar custos |
| Gestor/comprador | Usuários, catálogo, contagens, decisões, pedidos e ajustes justificados | Todos os dados da própria loja | Acessar outra loja |
| Recebimento | Recebimentos de pedidos da própria loja | Pedidos liberados e saldos sem custo | Criar pedido, decidir solicitação, alterar preço ou fechar contagem |

Os casos de uso e as políticas RLS verificam `user_store_roles` e restringem toda leitura e escrita à loja autorizada. A sessão é gerenciada pelo Supabase Auth; tokens e chaves privadas nunca são expostos ao navegador.

## 3.5 Escalabilidade

- Índices em status, produto, período e chaves estrangeiras.
- Paginação nos históricos.
- Processamento assíncrono para previsão.
- Cache apenas para consultas estáveis.
- Separação entre dados transacionais e agregações.
- Campo `store_id` previsto no modelo para expansão futura.
- Workers para tarefas pesadas.

## 3.6 Infraestrutura e deploy

### Ambientes

- Desenvolvimento.
- Homologação.
- Produção.

### Pipeline sugerido

1. Pull request.
2. Lint.
3. Type check.
4. Testes unitários.
5. Testes de integração.
6. Build.
7. Deploy em homologação.
8. Aprovação.
9. Deploy em produção.

### Operação

- Migrações versionadas.
- Rollback documentado.
- Backup verificado.
- Logs centralizados.
- Alertas de falha.
- Monitoramento de latência.
- Monitoramento das tarefas de previsão.

### Execução da aplicação

Durante o desenvolvimento, frontend e API podem ser executados com Node.js e
Python. Em produção, ambos são serviços do mesmo projeto Vercel Services e o
MVP usa exclusivamente o Supabase Cloud para banco/Auth/Storage; portanto não
exige Docker, Supabase CLI ou um computador ligado em tempo integral.

1. Copiar os `.env.example` para `.env.local` no frontend e `.env` no backend.
2. Preencher as variáveis do projeto Supabase de desenvolvimento.
3. Subir a API localmente com `uvicorn src.main:app --reload --port 8000`, se
   necessário para desenvolvimento.
4. Subir o frontend com `npm run dev`, se necessário para desenvolvimento.
5. Aplicar as migrations no SQL Editor do projeto Supabase Cloud.
6. Para produção, configurar o único projeto Vercel Services conforme
   `docs/deployment/README.md`.

O ambiente de produção usa um projeto Supabase separado e não compartilha chaves,
dados ou ambientes com desenvolvimento. O banco permanece gerenciado pelo
Supabase Cloud.

### Variáveis de ambiente mínimas

| Serviço | Variáveis obrigatórias |
|---|---|
| Projeto Vercel — serviço backend | `APP_ENV`, `API_PUBLIC_URL`, `FRONTEND_ORIGIN`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `INITIAL_SETUP_TOKEN` |
| Projeto Vercel — serviço frontend | `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, `NEXT_PUBLIC_API_URL=/api` |
| Supabase Cloud | URL, publishable key e service role configuradas no ambiente correto; nunca versionar chaves |

Chaves Supabase privadas, DSNs e tokens reais nunca entram no repositório. `.env.example` contém apenas nomes e valores de exemplo. Em homologação e produção, as chaves são configuradas no provedor de deploy; a `SUPABASE_SERVICE_ROLE_KEY` nunca recebe prefixo `NEXT_PUBLIC_`.

### Backup e restauração do Supabase

- Desenvolvimento usa o plano Free; produção usa plano pago quando a operação exigir disponibilidade contínua, backups e ausência de pausa por inatividade.
- O plano Free inclui limites de uso e pode pausar projetos com baixa atividade; ele não deve ser tratado como garantia de disponibilidade 24 horas.
- Em produção, o plano contratado deve ter backups automáticos compatíveis com o RPO definido. O banco permanece no Supabase; migrations SQL continuam versionadas no repositório.
- Uma vez por mês, restaura-se um backup em projeto isolado ou ambiente de homologação, executa-se verificação de integridade e registra-se o resultado.
- Storage e banco são tratados separadamente: backup do banco não substitui backup dos arquivos do Storage.

## 3.7 Estratégia preditiva

### Fase inicial definida

O MVP calcula a previsão mensal pela média móvel ponderada dos últimos três consumos válidos, com pesos 50%, 30% e 20% do mais recente para o mais antigo. A versão da regra é `mwp_3_v1` e é persistida junto à previsão.

Com menos de três fechamentos válidos, o sistema não promete previsão: mostra o consumo disponível como referência e exige decisão manual do gestor. Consumo nulo é válido; consumo negativo fica em revisão e é excluído da série.

### Evolução posterior

Após seis fechamentos válidos, o sistema poderá comparar média móvel ponderada, suavização exponencial e tendência linear por WAPE. Um modelo só substitui o baseline quando reduzir WAPE no backtesting temporal sem aumentar viés material.

### Regras

- Não prometer precisão sem validação.
- Registrar método e versão.
- Manter baseline simples.
- Evitar MAPE quando houver valores próximos de zero.
- Aplicar backtesting temporal.
- Detectar outliers.
- Registrar confiança da previsão.

---

# 4. Documento de Design Técnico — TDD

## 4.1 Módulos de domínio

- Autenticação.
- Usuários e perfis.
- Produtos.
- Opções de caixa.
- Solicitações.
- Contagens.
- Estoque.
- Consumo.
- Previsões.
- Recomendações.
- Compras.
- Recebimentos.
- Fornecedor.
- Preços.
- Auditoria.
- Notificações.

## 4.2 Padrões recomendados

| Padrão | Uso |
|---|---|
| Service Layer | Orquestrar regras de aplicação |
| Repository | Isolar persistência |
| Use Cases | Representar operações de negócio |
| Strategy | Alternar métodos de previsão |
| Factory | Selecionar modelo preditivo |
| State Machine | Controlar status de solicitações e pedidos |
| Adapter | Preparar integrações futuras |
| DTO + Schema Validation | Validar entrada e saída |
| Domain Events | Registrar eventos relevantes |

## 4.3 Estrutura de diretórios

```text
frontend/
├── src/
│   ├── app/               # App Router
│   ├── components/
│   ├── features/
│   ├── integrations/
│   ├── services/ hooks/ contexts/
│   ├── types/ utils/ assets/
│   └── styles/
├── public/
├── tests/
├── legacy/d1-starter/     # artefatos opcionais preservados
└── next.config.ts

backend/
├── src/
│   ├── api/v1/
│   ├── core/
│   ├── models/ schemas/
│   ├── services/ repositories/
│   ├── integrations/ utils/
│   └── main.py
├── scripts/
├── tests/unit/ integration/ fixtures/
├── pyproject.toml
└── .env.example

vercel.json                  # serviços frontend/backend e roteamento compartilhado

supabase/
├── migrations/ policies/ functions/ seed/

docs/
├── architecture/ api/ database/ setup/ deployment/
```

## 4.4 Modelo lógico de dados

### Principais tabelas

| Tabela | Finalidade |
|---|---|
| users | Perfil da aplicação vinculado a `auth.users` |
| roles | Perfis |
| user_store_roles | Associação usuário, perfil e loja |
| stores | Unidades |
| products | Produtos estocáveis, sempre medidos em unidades |
| product_package_options | Opções de compra por caixa/pacote, com unidades por embalagem e preço vigente |
| suppliers | Fornecedores |
| requisitions | Solicitações da cozinha |
| requisition_items | Itens solicitados |
| inventory_counts | Cabeçalho da contagem mensal |
| inventory_count_items | Quantidades contadas |
| inventory_movements | Livro-razão imutável: recebimento, ajuste e acerto de contagem |
| purchase_orders | Pedidos ao fornecedor |
| purchase_order_items | Itens comprados |
| receipts | Recebimentos |
| receipt_items | Quantidades efetivamente recebidas |
| consumption_records | Consumo calculado |
| demand_forecasts | Previsões por produto |
| purchase_recommendations | Recomendações de compra |
| manager_decisions | Decisões do gestor |
| manager_decision_items | Decisão e justificativa por item solicitado |
| purchase_order_item_sources | Vínculo auditável entre item comprado e origem (solicitação/decisão) |
| audit_logs | Auditoria |
| notifications | Notificações |
| idempotency_keys | Chave, usuário, rota, status e resposta das operações repetíveis |

### Campos, integridade e unidades

Todos os identificadores são `uuid`. Valores monetários usam `numeric(12,2)` e quantidades usam `integer` não negativo, exceto `inventory_movements.quantity_delta`, que usa `integer` assinado. Datas usam `timestamptz`; o fuso operacional da Loja 1 é `America/Sao_Paulo`.

| Entidade | Campos/restrições indispensáveis |
|---|---|
| `stores` | `id`, `name`, `timezone`, `active` |
| `users` | `id` (FK para `auth.users.id`), `email` único, `name`, `active`, `must_change_profile` |
| `user_store_roles` | `user_id`, `store_id`, `role_id`; `unique(user_id, store_id, role_id)` |
| `products` | `store_id`, `sku` único por loja, `name`, `active`, `reorder_lead_time_days`, `safety_coverage_days` |
| `requisitions` | `store_id`, `created_by`, `status`, `priority`, `notes`, `previous_requisition_id` opcional |
| `product_package_options` | `product_id`, `supplier_id`, `label`, `units_per_package > 0`, `package_price >= 0`, `min_packages >= 1`, `active`, `valid_from`, `valid_to` |
| `inventory_counts` | `store_id`, `reference_month`, `status`, `opened_at`, `closed_at`, `unique(store_id, reference_month)` |
| `inventory_count_items` | `count_id`, `product_id`, `counted_units >= 0`, `unique(count_id, product_id)` |
| `inventory_movements` | `store_id`, `product_id`, `occurred_at`, `quantity_delta` (nunca zero), `type`, `source_type`, `source_id`, `created_by`; `unique(source_type, source_id, product_id, type)` |
| `purchase_orders` | `store_id`, `supplier_id`, `status`, `ordered_at`, `expected_delivery_date` |
| `purchase_order_items` | `purchase_order_id`, `product_id`, `package_option_id`, `ordered_packages`, `ordered_units`, `unit_price_snapshot`; `unique(purchase_order_id, product_id, package_option_id)` |
| `purchase_order_item_sources` | `purchase_order_item_id`, `requisition_item_id`, `manager_decision_item_id`; uma origem por linha, sem duplicidade |
| `receipt_items` | `receipt_id`, `purchase_order_item_id`, `received_units >= 0`, `accepted_units >= 0`, `damaged_units >= 0`; `accepted_units + damaged_units <= received_units` |
| `idempotency_keys` | `key`, `user_id`, `route`, `request_hash`, `response_status`, `response_body`, `expires_at`; `unique(key, user_id, route)` |

`quantity_delta` é positivo somente para entradas e ajustes positivos; consumo não é lançado diariamente no MVP. O saldo exibido é a soma das movimentações por produto. O encerramento de uma contagem cria um movimento de ajuste igual a `quantidade_contada - saldo_calculado`, preservando a trilha de auditoria. Não há edição ou exclusão de movimentação confirmada: correções são novos movimentos de ajuste com justificativa. Fechamentos, recebimentos e confirmações de pedido usam uma única transação PostgreSQL via função RPC, gravando a `idempotency_key`, entidades de negócio, auditoria e movimentações, ou não gravando nada. Linhas envolvidas são bloqueadas com `FOR UPDATE` dentro da função transacional.

## 4.5 Diagrama ER

```mermaid
erDiagram
    USERS ||--o{ USER_STORE_ROLES : has
    ROLES ||--o{ USER_STORE_ROLES : assigned
    STORES ||--o{ USER_STORE_ROLES : scopes

    STORES ||--o{ PRODUCTS : manages
    STORES ||--o{ INVENTORY_COUNTS : owns
    STORES ||--o{ INVENTORY_MOVEMENTS : owns
    SUPPLIERS ||--o{ PRODUCT_PACKAGE_OPTIONS : offers
    PRODUCTS ||--o{ PRODUCT_PACKAGE_OPTIONS : has

    USERS ||--o{ REQUISITIONS : creates
    REQUISITIONS ||--|{ REQUISITION_ITEMS : contains
    PRODUCTS ||--o{ REQUISITION_ITEMS : requested

    INVENTORY_COUNTS ||--|{ INVENTORY_COUNT_ITEMS : contains
    PRODUCTS ||--o{ INVENTORY_COUNT_ITEMS : counted
    PRODUCTS ||--o{ INVENTORY_MOVEMENTS : moves

    PURCHASE_ORDERS ||--|{ PURCHASE_ORDER_ITEMS : contains
    SUPPLIERS ||--o{ PURCHASE_ORDERS : supplies
    PRODUCTS ||--o{ PURCHASE_ORDER_ITEMS : purchased

    PURCHASE_ORDERS ||--o{ RECEIPTS : receives
    RECEIPTS ||--|{ RECEIPT_ITEMS : contains
    PURCHASE_ORDER_ITEMS ||--o{ RECEIPT_ITEMS : received_as

    PRODUCTS ||--o{ CONSUMPTION_RECORDS : has
    PRODUCTS ||--o{ DEMAND_FORECASTS : forecasts
    PRODUCTS ||--o{ PURCHASE_RECOMMENDATIONS : recommends

    REQUISITIONS ||--o{ MANAGER_DECISIONS : decided
    MANAGER_DECISIONS ||--o{ MANAGER_DECISION_ITEMS : has
    REQUISITION_ITEMS ||--o| MANAGER_DECISION_ITEMS : resolved_by
    PURCHASE_ORDER_ITEMS ||--o{ PURCHASE_ORDER_ITEM_SOURCES : has
    REQUISITION_ITEMS ||--o{ PURCHASE_ORDER_ITEM_SOURCES : sourced_by
    USERS ||--o{ AUDIT_LOGS : performs
```

## 4.6 Regras principais de cálculo

### Consumo mensal

```text
Consumo =
Quantidade contada no fechamento anterior
+ Unidades aceitas em recebimentos no período
+ Ajustes positivos no período
- Ajustes negativos no período
- Quantidade contada no fechamento atual
```

O cálculo é feito por produto e entre dois fechamentos consecutivos. Resultado negativo não é consumo: o fechamento fica com status `needs_review`, exige justificativa do gestor e não atualiza a previsão até ser resolvido. No primeiro fechamento de cada produto, o consumo é `null` e não alimenta previsão.

### Horizonte de cobertura

```text
Prazo de entrega configurado por produto (padrão: 15 dias)
+ Cobertura de segurança configurada por produto (padrão: 7 dias)
= horizonte de compra em dias
```

A previsão mensal é convertida em consumo diário usando os dias do período de referência. Todo cálculo de necessidade usa **unidades**.

### Necessidade líquida

```text
Necessidade líquida =
Consumo diário previsto × horizonte de compra
+ Consumo diário previsto × dias de cobertura de segurança
- Saldo atual em unidades
- Unidades ainda pendentes de recebimento em pedidos `ordered`, `awaiting_delivery` ou `partially_received`
```

O resultado é limitado a zero antes da otimização. Recebimentos parciais reduzem a pendência pelo total efetivamente aceito. Pedido em rascunho, cancelado ou atrasado não entra na cobertura automaticamente; o gestor pode incluí-lo de forma explícita e auditada.

### Otimização de caixas

O motor deve procurar combinações que:

1. atendam à necessidade;
2. evitem falta;
3. minimizem custo;
4. reduzam sobra;
5. respeitem opções disponíveis.

O algoritmo avalia somente opções ativas do fornecedor único e retorna, para cada produto: necessidade em unidades, combinação de caixas, unidades compradas, sobra, custo previsto e versão da regra. O desempate é: menor custo total, menor sobra e menor número de caixas. Se não houver opção de embalagem/preço ativo, a recomendação é bloqueada e sinalizada ao gestor.

## 4.7 Estados de solicitação

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> sent: enviar
    draft --> cancelled: cancelar
    sent --> under_review: assumir análise
    sent --> cancelled: cancelar
    under_review --> approved: todos os itens aprovados
    under_review --> partially_approved: ao menos um item aprovado e um reduzido/rejeitado
    under_review --> rejected: todos os itens rejeitados
    approved --> converted_to_order: criar pedido
    partially_approved --> converted_to_order: criar pedido
    converted_to_order --> fulfilled: pedido integralmente recebido ou encerrado
```

Os valores persistidos e devolvidos pela API são os identificadores em inglês acima; a interface mostra os rótulos em português. A decisão é por item, com `approved_units` e `rejection_reason` quando aplicável. Uma solicitação possui uma decisão final imutável; para rever a decisão, o gestor cria uma nova solicitação vinculada à anterior.

## 4.8 Estados de pedido

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> ordered: confirmar pedido ao fornecedor
    draft --> cancelled: cancelar
    ordered --> awaiting_delivery
    ordered --> cancelled: cancelar antes de qualquer recebimento
    awaiting_delivery --> partially_received
    awaiting_delivery --> received
    awaiting_delivery --> overdue
    overdue --> awaiting_delivery: reagendar
    overdue --> partially_received
    overdue --> received
    partially_received --> partially_received: novo recebimento
    partially_received --> received
    awaiting_delivery --> closed_with_divergence: encerrar sem saldo pendente
    partially_received --> closed_with_divergence: encerrar sem saldo pendente
```

`received` significa que todas as unidades pedidas foram aceitas. `closed_with_divergence` encerra pedido com falta, dano ou item incorreto, sempre com motivo. Cada confirmação de recebimento é idempotente por `Idempotency-Key`; uma repetição não pode gerar nova movimentação de estoque.

---

# 5. Especificação de API

## 5.1 Convenções

- Autenticação: Supabase Auth emite access token JWT e refresh token. O frontend Next.js usa `@supabase/ssr` com cookies seguros; chamadas ao FastAPI enviam o access token no header `Authorization: Bearer`.
- Endpoints FastAPI retornam `401` sem token válido e `403` sem permissão. RLS também deve negar o acesso indevido mesmo se a API for chamada diretamente.
- O `store_id` é aceito como contexto explícito nas rotas desta primeira fatia
  e sempre é validado contra `user_store_roles`; ele nunca concede autorização
  por si só. Quando o seletor de loja estiver concluído, o contexto poderá ser
  derivado da sessão.
- Payloads e respostas usam `snake_case`, UUIDs e datas ISO 8601 com fuso.
- `422` representa validação de campos; `409`, transição inválida, duplicidade ou conflito de concorrência; `404`, recurso inexistente ou inacessível.
- Rotas que criam recebimento, fecham contagem ou confirmam pedido exigem cabeçalho `Idempotency-Key` UUID. O mesmo valor devolve a resposta original sem repetir o efeito.
- Toda mutação registra `actor_id`, horário, entidade, ação, antes/depois e `request_id` em `audit_logs`.

Resposta de erro padrão:

```json
{
  "error": "INVALID_STATE_TRANSITION",
  "message": "A solicitação não pode ser decidida neste estado.",
  "fields": {}
}
```

## 5.2 Catálogo de endpoints do MVP

O catálogo abaixo descreve o escopo completo planejado. Nesta etapa estão
implementados `GET /health`, o catálogo autenticado de produtos e a primeira
fatia de solicitações. As demais rotas entram conforme a sequência de
desenvolvimento.

| Método e rota | Perfil | Finalidade |
|---|---|---|
| Supabase Auth `signInWithPassword` | Público | Autenticar e iniciar sessão |
| Supabase Auth `signOut` | Autenticado | Encerrar sessão |
| Supabase Auth `getUser` | Autenticado | Obter usuário atual |
| Supabase Auth `updateUser` | Autenticado | Alterar senha ou perfil permitido |
| `POST /api/v1/users` | Gestor | Cadastrar usuário e atribuir perfil na loja |
| `PATCH /api/v1/users/{id}` | Gestor | Ativar, desativar ou alterar perfil de usuário da loja |
| `POST /api/v1/users/{id}/reset-password` | Gestor | Definir senha temporária e exigir troca no próximo acesso |
| `GET /api/v1/products` | Todos | Listar produtos ativos permitidos ao perfil |
| `POST/PATCH /api/v1/products` | Gestor | Cadastrar ou manter produto da loja |
| `POST/PATCH /api/v1/product-package-options` | Gestor | Cadastrar ou manter opção de caixa e preço |
| `POST/PATCH /api/v1/suppliers` | Gestor | Manter o fornecedor único |
| `POST /api/v1/requisitions` | Cozinha | Criar rascunho |
| `GET /api/v1/requisitions` | Cozinha/Gestor | Listar solicitações visíveis com filtros |
| `GET /api/v1/requisitions/{id}` | Cozinha/Gestor | Consultar detalhe, decisão e status |
| `PATCH /api/v1/requisitions/{id}` | Cozinha | Editar somente rascunho |
| `POST /api/v1/requisitions/{id}/send` | Cozinha | Validar e enviar rascunho |
| `POST /api/v1/requisitions/{id}/cancel` | Cozinha/Gestor | Cancelar em estado permitido |
| `POST /api/v1/requisitions/{id}/decision` | Gestor | Registrar decisão por item |
| `GET /api/v1/recommendations` | Gestor | Consultar recomendação e insumos de cálculo |
| `POST /api/v1/purchase-orders` | Gestor | Criar pedido a partir de itens decididos/recomendados |
| `GET /api/v1/purchase-orders` | Gestor/Recebimento | Listar pedidos autorizados |
| `POST /api/v1/purchase-orders/{id}/confirm` | Gestor | Confirmar pedido ao fornecedor |
| `POST /api/v1/purchase-orders/{id}/receipts` | Recebimento | Registrar conferência e entrada aceita |
| `POST /api/v1/inventory-counts` | Gestor | Abrir contagem mensal |
| `GET /api/v1/inventory-counts/{id}` | Cozinha/Gestor | Obter contagem e progresso |
| `PUT /api/v1/inventory-counts/{id}/items/{product_id}` | Cozinha | Salvar quantidade em unidades |
| `POST /api/v1/inventory-counts/{id}/close` | Cozinha/Gestor | Fechar, gerar ajuste e consumo ou revisão |
| `GET /api/v1/inventory/balances` | Gestor/Recebimento | Consultar saldos por produto |

## 5.3 Contratos críticos

### Autenticação e provisionamento

O primeiro gestor é criado pela tela `/setup`, que chama `POST /api/v1/onboarding/bootstrap`. O backend valida um `INITIAL_SETUP_TOKEN` mantido somente no ambiente do servidor e usa a API administrativa do Supabase para criar o usuário no Auth, a primeira loja, o perfil em `public.users` e o vínculo `manager` em `public.user_store_roles`. A operação só é aceita enquanto não existir usuário de aplicação e não há criação manual no Dashboard ou por SQL. A `service_role` nunca chega ao navegador.

O frontend usa o fluxo PKCE/SSR do Supabase, mantém a sessão em cookies seguros e encaminha o access token à API FastAPI. O backend valida a assinatura/claims do token e usa o `auth.uid()` da sessão para as consultas com RLS. Dados de autorização ficam em `user_store_roles` ou `app_metadata` controlado pelo servidor; nunca em `user_metadata` editável pelo usuário.

`POST /api/v1/users` recebe `name`, `email`, `role` (`kitchen`, `manager` ou `receiving`) e cria o usuário no Supabase Auth e o vínculo de perfil em operação controlada. Se o vínculo falhar, o usuário Auth recém-criado é removido pelo fluxo administrativo do servidor e a operação é auditada. A pessoa usa o fluxo de confirmação/troca de senha do Supabase. O gestor não pode desativar ou remover o perfil do último gestor ativo da loja. Recuperação de senha usa o fluxo do Supabase Auth e fica sujeita à configuração de e-mail/SMTP do projeto.

### Criar e enviar solicitação

`POST /api/v1/requisitions` cria sempre uma solicitação `draft`; itens usam unidades. Produtos repetidos são rejeitados no mesmo payload. A existência de outra solicitação aberta é apenas um aviso ao gestor, nunca bloqueia uma necessidade operacional legítima.

```json
{
  "store_id": "uuid-loja-1",
  "priority": "normal",
  "notes": "Produção da próxima semana.",
  "items": [{ "product_id": "uuid-produto-1", "requested_units": 500, "notes": null }]
}
```

`POST /api/v1/requisitions/{id}/send` não recebe corpo. Exige ao menos um item, atualiza o estado para `sent` e devolve a solicitação completa.

### Decisão do gestor

`POST /api/v1/requisitions/{id}/decision` aceita solicitação em `sent` ou `under_review`. Nesta primeira fatia, `suggested_units` usa a quantidade solicitada como baseline; quando o motor de recomendação estiver disponível, o valor será calculado no servidor e o cliente continuará sem poder informá-lo.

```json
{
  "justification": "Estoque atual cobre parte da necessidade.",
  "items": [
    {
      "requisition_item_id": "uuid-item",
      "approved_units": 500,
      "rejection_reason": null
    }
  ]
}
```

`approved_units` deve ser zero ou positivo. Item com zero exige `rejection_reason`; diferença maior que 10% entre sugestão e aprovado exige `justification`. A API define `approved`, `partially_approved` ou `rejected` a partir dos itens.

### Pedido e recebimento

`POST /api/v1/purchase-orders` aceita itens aprovados e/ou recomendados, sempre com uma `package_option_id` ativa. O servidor calcula `ordered_units = ordered_packages × units_per_package`, grava preço como snapshot e preserva a origem de cada item.

`POST /api/v1/purchase-orders/{id}/receipts` aceita um ou mais itens, cada um com `received_units`, `accepted_units`, `damaged_units` e `divergence_reason` quando houver diferença. Apenas `accepted_units` gera `inventory_movements` de entrada. A soma aceita em todos os recebimentos não pode ultrapassar `ordered_units`; exceções exigem encerramento explícito pelo gestor com auditoria.

### Contagem

Ao abrir uma contagem, o sistema cria itens para todos os produtos ativos da loja. `PUT` aceita `counted_units >= 0` e permite salvar progresso. O fechamento só ocorre uma vez, com todos os itens preenchidos; cria ajustes de saldo e o registro de consumo de forma transacional.

---

# 6. Estratégia de Qualidade — QA

## 6.1 Plano de testes

| Tipo | Objetivo |
|---|---|
| Unitário | Validar regras isoladas |
| Integração | Validar banco, serviços e APIs |
| API | Validar contratos e códigos HTTP |
| E2E | Validar jornadas reais |
| Autorização | Validar permissões por perfil |
| PWA | Validar instalação, cache e responsividade |
| Acessibilidade | Validar contraste, foco e navegação |
| Desempenho | Validar tempo de resposta |
| Segurança | Validar Supabase Auth, JWT, RLS, autorização por loja/perfil e entradas |
| Migração | Validar importação da planilha |
| Previsão | Validar erro e estabilidade |
| Regressão | Garantir que alterações não quebrem fluxos |

## 6.2 Testes críticos

- Solicitação sem item.
- Solicitação duplicada.
- Contagem incompleta.
- Fechamento mensal duplicado.
- Consumo calculado negativo.
- Produto sem preço.
- Produto sem opção de caixa.
- Pedido parcial.
- Divergência no recebimento.
- Quantidade recebida maior que a pedida.
- Gestor alterando recomendação.
- Pedido já finalizado.
- Usuário sem permissão.
- Falha durante fechamento.
- Previsão sem histórico suficiente.
- Caixa com quantidade inválida.
- Concorrência entre atualizações.
- Repetição de requisição com a mesma `Idempotency-Key`.
- Usuário da cozinha tentando consultar pedido de outra loja.
- Movimento de estoque duplicado para o mesmo item de recebimento.
- Fechamento com consumo negativo e posterior resolução pelo gestor.
- Produto inativo em uma contagem já aberta.
- Preço de caixa expirado ou opção de embalagem inativa.
- Login com senha inválida, bloqueio após tentativas repetidas e troca obrigatória de senha temporária.
- Gestor criando usuário somente na própria loja e cozinha sem acesso a cadastro de usuários.
- Rejeição de chamada sem Bearer token válido e bloqueio por RLS para outra loja.

## 6.3 Testes da previsão

- Separação temporal treino/teste.
- Backtesting.
- Comparação com baseline.
- Prevenção de vazamento de dados.
- Teste com histórico curto.
- Teste com consumo zero.
- Avaliação de viés.
- Monitoramento de MAE, RMSE e WAPE.
- Comparação de modelos.
- Regressão de modelo.
- Intervalo de confiança.

## 6.4 Release Checklist

### Produto

- [ ] Requisitos aprovados.
- [ ] Critérios de aceitação atendidos.
- [ ] Fluxos validados com usuários.
- [ ] Permissões revisadas.
- [ ] Dia fixo de contagem definido.

### Desenvolvimento

- [ ] Pull requests revisados.
- [ ] Lint aprovado.
- [ ] Type checking aprovado.
- [ ] Testes unitários aprovados.
- [ ] Testes de integração aprovados.
- [ ] Testes E2E aprovados.
- [ ] Migrações revisadas.
- [ ] Dependências auditadas.

### Segurança

- [ ] Segredos fora do código.
- [ ] RLS e autorização por loja/perfil testadas.
- [ ] Perfis testados.
- [ ] Logs de auditoria ativos.
- [ ] Rate limiting configurado.
- [ ] Backups verificados.
- [ ] Restauração mensal do backup registrada.

### Dados

- [ ] Importação da planilha validada.
- [ ] Duplicidades tratadas.
- [ ] Produtos e códigos conferidos.
- [ ] Preços conferidos.
- [ ] Opções de caixa conferidas.
- [ ] Cálculos validados.
- [ ] Baseline preditivo validado.

### Operação

- [ ] Monitoramento ativo.
- [ ] Plano de rollback definido.
- [ ] Produção validada.
- [ ] Responsáveis definidos.
- [ ] Usuários treinados.
- [ ] Fluxo de recebimento testado.
- [ ] Suporte inicial definido.

## 6.5 Critérios objetivos de pronto

Uma funcionalidade só é considerada pronta quando possui caso de uso, validação de entrada, autorização por loja e perfil testada, auditoria, testes automatizados proporcionais ao risco e tratamento de estado inválido. Fluxos que alteram estoque devem ser transacionais e idempotentes.

A versão inicial será aceita quando as jornadas de solicitação, decisão, pedido, recebimento e contagem mensal forem executadas em homologação com dados de teste, sem ajuste manual no banco.

---

# 7. Premissas, riscos e decisões do MVP

## 7.1 Premissas

- Existe um único fornecedor.
- Os preços permanecem relativamente estáveis.
- A contagem é mensal e realizada no mesmo dia para todos os produtos.
- A PWA é o canal oficial de solicitação.
- O gestor toma a decisão final.
- O recebimento é feito pela Loja 1.
- O estoque só aumenta após confirmação do recebimento.

## 7.2 Riscos

| Risco | Impacto | Mitigação |
|---|---|---|
| Histórico insuficiente | Previsões pouco confiáveis | Começar com baseline estatístico |
| Contagem incorreta | Consumo e compra incorretos | Revisão e validação obrigatória |
| Usuários continuarem no WhatsApp | Baixa adoção | Tornar PWA simples e oficial |
| Pedido não confirmado no recebimento | Estoque inconsistente | Alertas e pendências |
| Produto sem preço | Recomendação incompleta | Bloqueio ou aviso crítico |
| Caixa cadastrada incorretamente | Compra errada | Validação de cadastro |
| Falha de conexão | Operação interrompida | Cache, rascunho local e reenvio |
| Alterações sem justificativa | Baixa auditabilidade | Exigir justificativa em desvios relevantes |

## 7.3 Decisões fechadas para o MVP

| Tema | Decisão |
|---|---|
| Nome do projeto | Controle de Embalagens da Rotisseria |
| Stack | Next.js App Router + TypeScript no frontend; Python + FastAPI + `supabase-py`; Supabase Cloud PostgreSQL/Auth/Storage |
| Usuário inicial | Criado pelo fluxo `/setup`, com token de configuração no backend; a operação cria Auth, loja, perfil e vínculo de gerente no Supabase Cloud |
| Senhas | Gerenciadas pelo Supabase Auth; recuperação usa o fluxo do Supabase e requer configuração de e-mail/SMTP |
| Sessão | Access/refresh token do Supabase, SSR com cookies seguros no frontend e Bearer token para a API |
| Contagem | Mensal, aberta no primeiro dia útil e encerrada até o terceiro dia útil; permanece editável até o fechamento |
| Feriado | Abertura e prazo passam para o próximo dia útil |
| Estoque de segurança | 7 dias de consumo previsto, configurável por produto; sem histórico, a compra é decisão manual do gestor |
| Prazo de entrega | 15 dias, configurável por produto |
| Urgência | `normal` ou `urgent`; urgência exige observação e gera destaque, sem aprovar compra automaticamente |
| Justificativa | Obrigatória para rejeição, ajuste acima de 10% da sugestão, ajuste de estoque e encerramento com divergência |
| Notificações | Notificações dentro do sistema; e-mail fica fora do MVP |
| Importação histórica | CSV validado por modelo fornecido, executado por gestor e registrado em auditoria antes do primeiro fechamento |
| Retenção de auditoria | 5 anos; logs não são alteráveis pela aplicação |
| Offline | PWA armazena rascunhos e preenchimentos locais; envio, fechamento e recebimento exigem conexão e têm reenvio idempotente |
| Métrica de previsão | WAPE como métrica principal; MAE como indicador complementar; previsão só é exibida como confiável após 3 fechamentos válidos |

---

# 8. Sequência de desenvolvimento

Seguir esta ordem. Não iniciar uma etapa que dependa de dados ou regras ainda não implementados na etapa anterior.

| Etapa | Entrega | Só avançar quando |
|---|---|---|
| 1. Base do projeto | Repositório com `frontend/`, `backend/`, `.env.example`, lint e testes; Supabase Cloud configurado | Frontend e API sobem; a API responde health check; conexão com o projeto Cloud é validada quando configurada |
| 2. Banco e autenticação | Migrations SQL, tabelas de usuários/lojas/perfis, onboarding pelo sistema, Supabase Auth, SSR, Bearer token e RLS | Gestor inicial acessa o sistema; cozinha e recebimento não acessam rotas de gestor |
| 3. Cadastros | Produtos, fornecedor e opções de caixa/preço | Gestor consegue manter catálogo válido; produto sem caixa/preço ativo é bloqueado na compra |
| 4. Solicitações | PWA da cozinha: rascunho, envio, cancelamento e acompanhamento de status; lista para gestor | Cozinha substitui o pedido por WhatsApp em homologação |
| 5. Estoque e contagem | Abertura, preenchimento e fechamento de contagem; `inventory_movements`, saldo e autorização por papel | Fechamento gera ajuste de saldo de forma transacional, sem duplicidade |
| 6. Previsão e recomendação | Média móvel ponderada, cobertura, estoque de segurança e otimização de caixas | Gestor visualiza cálculo, insumos e bloqueios de cada recomendação |
| 7. Decisão e compras | Decisão por item, pedido ao fornecedor, estados e histórico de custos | Solicitação aprovada é convertida em pedido com origem auditável |
| 8. Recebimento | Conferência integral/parcial, divergências e entrada no estoque | Recebimento atualiza saldo apenas pelas unidades aceitas |
| 9. Acabamento operacional | Notificações internas, PWA offline para rascunhos/contagem, acessibilidade e observabilidade | Fluxos operacionais funcionam em celular, tablet e computador |
| 10. Homologação e produção | Importação CSV, testes E2E, backup/restauração, treinamento e deploy | Checklist de release completo e jornadas executadas sem intervenção no banco |

## Ordem prática de trabalho

1. Implementar as etapas 1 e 2 no backend antes de criar telas de negócio.
2. Nas etapas 3 a 8, entregar cada recurso completo: migration, API, autorização, testes e tela correspondente. As etapas de usuários, contagem e recebimento já possuem essa primeira implementação.
3. Começar a previsão somente depois que a contagem e as movimentações de estoque estiverem confiáveis.
4. Não liberar pedido ou recebimento sem idempotência, RPC transacional e RLS testados.
5. Tratar a etapa 10 como condição para uso real na Loja 1, não como trabalho opcional.

---

# Conclusão

O sistema deve ser construído com foco inicial em três pontos:

1. substituir o WhatsApp como canal de solicitação;
2. estruturar o controle mensal de estoque e consumo;
3. apoiar a decisão de compra com previsão e recomendação auditável.

A primeira versão deve priorizar simplicidade, rastreabilidade e qualidade dos dados. Modelos preditivos mais sofisticados devem ser introduzidos somente após a formação de histórico confiável.
 
