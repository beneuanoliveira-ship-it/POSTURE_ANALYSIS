# Supabase — preparação do backend

Esta pasta contém a primeira migration proposta para PostgreSQL/Supabase. **Ela ainda não foi aplicada a nenhum projeto.** O repositório não contém URL, anon key, service-role key ou credenciais.

## Pré-requisitos para o responsável pelo projeto

- Projeto Supabase de desenvolvimento separado de qualquer ambiente de produção.
- Supabase CLI instalado e autenticado localmente.
- Docker disponível para executar a stack local, quando aplicável.
- Backup e projeto descartável para ensaiar migrations.
- Nunca colocar `.env`, tokens, senha, `service_role` ou dumps com dados pessoais no Git.

## Estrutura inicial

- `migrations/202611300001_initial_schema.sql`: tabelas, relações, funções auxiliares e políticas RLS iniciais.
- Identidade referenciada em `auth.users`; perfil público separado em `public.profiles`.
- Organizações isolam dados; memberships definem papéis.
- Profissionais só acessam alunos atribuídos; administradores institucionais têm acesso dentro da própria instituição.
- O aluno autenticado acessa o próprio registro.
- Criação de organização e membership inicial de administrador ocorre atomicamente por `public.create_organization(name)`.
- Criação de aluno e atribuição ao profissional ocorre atomicamente por `public.create_student_for_professional(org_id, display_name, user_id)`. Se o aluno já tiver conta, ele precisa ter membership `student` ativa na instituição.
- Criação de memberships adicionais continua reservada a um fluxo confiável de convite/provisionamento; a RPC de criação de aluno não cria contas nem envia convites.

## Fluxo local sugerido

1. Criar ambiente de desenvolvimento descartável.
2. Inicializar/vincular a CLI conforme a documentação oficial do Supabase.
3. Inspecionar a migration e aplicar somente no banco local de teste.
4. Verificar as tabelas, constraints, grants e políticas no painel/SQL editor.
5. Executar os testes negativos da matriz abaixo com usuários de teste distintos.
6. Descartar e recriar o banco local para comprovar que a migration é reproduzível.
7. Somente após revisão técnica independente, planejar aplicação em projeto remoto de desenvolvimento.

Comandos usuais da CLI (executar localmente, não no workflow público):

```bash
supabase start
supabase db reset
supabase status
```

Não executar `supabase db push` em produção nesta fase. O projeto ainda não foi escolhido/vinculado e as políticas precisam de revisão e testes reais.

## Matriz mínima de autorização

Preparar duas instituições (A e B), dois alunos (um por instituição), dois profissionais atribuídos e um profissional sem atribuição. Testar com sessões autenticadas distintas.

| Cenário | Resultado esperado |
|---|---|
| Aluno A lê o próprio perfil/anamnese | Permitido |
| Aluno A lê aluno B ou dados da instituição B | Negado |
| Profissional A atribuído lê seu aluno | Permitido |
| Profissional A não atribuído lê aluno da instituição A | Negado |
| Profissional A lê aluno da instituição B | Negado |
| Admin A lê dados da instituição A | Permitido |
| Admin A lê dados da instituição B | Negado |
| Aluno tenta inserir avaliação profissional | Negado |
| Aluno tenta criar consentimento em nome de outro aluno | Negado |
| Usuário tenta criar/alterar membership diretamente | Negado |
| Usuário tenta criar atribuição profissional diretamente | Negado |
| Cliente anônimo consulta qualquer tabela | Negado |
| Usuário tenta atualizar/excluir versões históricas | Negado |

## Limitações deliberadas desta primeira migration

- Ainda não implementa convite, matrícula, vínculo de profissionais, recuperação de conta ou interface de autenticação.
- Ainda não implementa RPC transacional para editar avaliação criando revisão antes da atualização; portanto, não há permissão de UPDATE na tabela de avaliações.
- Não há tabela de auditoria completa, armazenamento de imagens, retenção automatizada ou exportação LGPD.
- Não há política final de consentimento nem avaliação de base legal. A estrutura técnica não substitui análise jurídica.
- Campos JSONB preservam flexibilidade do MVP, mas exigirão validação de esquema no backend antes do uso real.
- A policy RLS é uma camada de defesa, não substitui validação na API, revisão de grants, testes de penetração e monitoramento.

## Gate antes de dados reais

Não inserir dados reais até que: migration seja executada e revisada em ambiente de desenvolvimento; todos os testes negativos passem; fluxo de convite/vínculo esteja implementado; auditoria e backups/restauração estejam operacionais; segurança e privacidade sejam revisadas; e a liberação seja aprovada explicitamente pelo responsável pelo tratamento.
