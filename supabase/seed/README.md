# Dados iniciais e onboarding

O primeiro usuário não é criado manualmente no Dashboard, no SQL Editor ou em
uma máquina local. O usuário é criado pelo próprio sistema, diretamente no
Supabase Cloud.

## Primeiro gerente

Depois de aplicar a migration inicial no Supabase Cloud:

1. Configure `INITIAL_SETUP_TOKEN` como segredo somente no ambiente do
   backend hospedado.
2. Abra a tela `/setup` do frontend.
3. Informe nome, e-mail, senha, nome da loja e o token de configuração.
4. O frontend chama `POST /api/v1/onboarding/bootstrap`.
5. O backend usa a `SUPABASE_SERVICE_ROLE_KEY`, exclusivamente no servidor,
   para criar o usuário no Supabase Auth, a loja em `public.stores`, o perfil
   em `public.users` e o vínculo `manager` em `public.user_store_roles`.

Essa rota só funciona enquanto `public.users` estiver vazio e deve ser usada uma
única vez. Ela não retorna a senha e não expõe a service role ao navegador.

Após o primeiro acesso, os demais usuários serão criados pelo painel do gerente
através de uma operação administrativa do backend. Não adicionar SQL manual de
onboarding a este diretório; novas cargas de dados de desenvolvimento devem ser
documentadas e executadas conforme a estratégia Cloud definida pelo projeto.
