# Arquitetura de backend — POSTURE_ANALYSIS

> Documento de arquitetura para a próxima fase. Não representa backend implantado, revisão jurídica, certificação de segurança ou autorização para inserir dados reais.

## 1. Estado atual e objetivo

A aplicação é um frontend estático publicado pelo GitHub Pages. Na branch `feature/student-onboarding-anamnesis`, a jornada do aluno e o painel profissional compartilham registros via `localStorage` no mesmo navegador e origem. Não existe API, autenticação, banco remoto, sincronização, isolamento entre instituições ou identidade verificada.

Objetivo da próxima fase: substituir gradualmente o armazenamento local por uma API e banco relacional, mantendo a experiência atual e garantindo que cada aluno e profissional só acesse os dados autorizados.

## 2. Recomendação técnica

Arquitetura recomendada: **PostgreSQL + API autenticada + controle de acesso no servidor**. Supabase/PostgreSQL foi adotado como alvo técnico da preparação do backend. A migration inicial e as instruções de desenvolvimento estão em [supabase/](../supabase/README.md). Nenhum projeto remoto foi criado ou conectado; a migration ainda precisa ser aplicada e testada em ambiente descartável antes de qualquer uso.

O frontend não deve acessar tabelas sensíveis com uma chave privilegiada. Chaves administrativas/service-role nunca podem ser incluídas em HTML, JavaScript público, repositório ou variáveis expostas ao navegador. Operações administrativas e validações críticas devem ocorrer no servidor.

### Componentes

1. **Frontend estático:** páginas de aluno, painel profissional e módulos de avaliação.
2. **Identidade:** provedor de autenticação com confirmação de e-mail, recuperação segura e encerramento de sessão.
3. **API/backend:** valida identidade, associação à instituição, papel, consentimento e regras de negócio.
4. **PostgreSQL:** dados relacionais, chaves estrangeiras, restrições e RLS como defesa adicional.
5. **Armazenamento privado:** somente se futuramente houver imagens/documentos; objetos privados com URLs temporárias e autorização no servidor.
6. **Observabilidade:** logs técnicos sem respostas de anamnese, imagens, tokens ou resultados identificáveis.

## 3. Modelo de dados proposto

| Entidade | Finalidade | Observações |
|---|---|---|
| `users` | Perfil vinculado ao usuário autenticado | O identificador vem do provedor de identidade, não de um nome digitado |
| `organizations` | Instituição, academia, clínica ou equipe | Unidade de isolamento multi-instituição |
| `memberships` | Relação usuário-instituição e papel | Papéis iniciais: `student`, `professional`, `admin` |
| `students` | Perfil administrativo do aluno | Separar dados de cadastro de credenciais de login |
| `consents` | Consentimentos e respectivas versões | Registrar finalidade, texto/versão, data e revogação |
| `anamneses` | Respostas contextuais do aluno | Acesso restrito; versionar alterações |
| `anamnesis_reviews` | Revisão profissional da anamnese | Revisor autenticado, status, observações e data |
| `assessments` | Avaliações posturais, cardiorrespiratórias e composição | Preservar modalidade, unidade, protocolo, equipamento e metadados |
| `assessment_revisions` | Versões anteriores de avaliações | Imutabilidade lógica; novas versões em vez de sobrescrita silenciosa |
| `audit_events` | Eventos relevantes de acesso/alteração | Gravados no servidor; nunca confiar em eventos enviados livremente pelo browser |

Todas as entidades pertencentes a uma instituição devem conter `organization_id`. A API deve verificar a associação ativa do usuário à mesma instituição em cada operação. Não basta ocultar botões no frontend.

## 4. Regras de autorização

- **Aluno:** pode consultar e atualizar somente o próprio perfil e dados permitidos; pode criar/atualizar sua anamnese e gerenciar consentimentos conforme política aprovada. Não pode criar avaliações profissionais nem revisar a própria anamnese.
- **Profissional:** pode acessar alunos vinculados à sua instituição e às suas permissões de atendimento; pode revisar anamneses e registrar avaliações. O papel profissional não concede acesso irrestrito a todas as instituições.
- **Administrador institucional:** gerencia membros e configurações da própria instituição; não recebe automaticamente acesso ao conteúdo clínico/avaliativo sem necessidade e autorização definidas.
- **Administrador da plataforma:** acesso excepcional, mínimo, justificado, temporário e auditado. Não criar conta administrativa compartilhada.
- **Acesso cruzado:** negar por padrão. Toda leitura, criação, edição, exportação e exclusão deve validar instituição, relação com o aluno e papel no backend.

A RLS deve reforçar as regras acima no banco. As políticas concretas só devem ser escritas depois de fechar os fluxos de vínculo aluno-profissional e o modelo de instituição; políticas genéricas ou permissivas podem expor dados entre usuários.

## 5. Regras de domínio e integridade

- A anamnese é autorrelato contextual, não diagnóstico, triagem clínica validada, atestado de aptidão ou liberação automática para teste.
- O direcionamento sugere assuntos para revisão; o profissional autenticado decide quais protocolos são apropriados.
- Nome digitado do avaliador não substitui identidade autenticada. O registro deve referenciar `auth_user_id` e preservar também o nome profissional exibido no momento da avaliação, quando necessário.
- Guardar unidades, protocolo/versão, equipamento/modelo/configuração, condições de coleta e origem. Não comparar séries sem metadados mínimos compatíveis.
- Alterações relevantes devem criar revisão com autor autenticado, data do servidor e motivo. Não permitir que o cliente defina livremente autor ou timestamp.
- Exclusões devem seguir política de retenção, obrigação legal e eventual anonimização; evitar exclusão em cascata acidental de histórico.
- Validações de formato no frontend melhoram usabilidade, mas validação de autorização, tipos, limites, unidades e consistência deve repetir-se no servidor.

## 6. Migração do localStorage

A migração deve ser gradual, com período de transição controlado:

1. Congelar e documentar o formato atual de `posture_analysis_mvp_v1`; manter exportação JSON como mecanismo de contingência.
2. Definir autenticação, instituições, vínculo de aluno e consentimento antes de importar qualquer registro.
3. Criar ambiente de desenvolvimento/teste com dados sintéticos e migrations versionadas.
4. Implementar API e políticas de autorização; testar isolamento entre duas instituições e três papéis.
5. Criar importador explícito: usuário autenticado seleciona arquivo local, visualiza prévia, confirma instituição/vínculo e importa. Não enviar automaticamente o conteúdo do navegador.
6. Validar contagens, vínculos, unidades, datas, histórico e avisos de qualidade; gerar relatório de importação.
7. Manter backup original protegido até conferência e aprovação; definir rollback antes da migração operacional.
8. Só depois de validação funcional, segurança, privacidade e operação, desativar gravações locais como fonte primária.

**Não migrar dados reais nesta etapa.** A beta atual deve continuar sendo testada apenas com dados fictícios.

## 7. Segurança, privacidade e operação — critérios mínimos

- HTTPS obrigatório; segredos somente no ambiente servidor; rotação e revogação de credenciais.
- MFA para papéis privilegiados; política de senha/sessão e recuperação de conta.
- RLS e testes automatizados negativos para leitura/escrita cruzada entre usuários e instituições.
- Minimização de dados: coletar apenas o necessário para a finalidade declarada.
- Consentimento informado com versão, finalidade, base legal e mecanismo de revogação revisados por responsável competente.
- Política documentada de retenção, correção, exportação, descarte e atendimento aos direitos dos titulares.
- Criptografia em trânsito e em repouso conforme recursos do provedor; gestão de chaves e backups.
- Backups automáticos, restauração testada e plano de continuidade.
- Logs sem conteúdo sensível; trilha de auditoria protegida contra alteração por usuários comuns.
- Revisão de vulnerabilidades, dependências, configuração de CORS, rate limiting, proteção contra abuso e incidentes.
- Revisão de conformidade com a LGPD e avaliação profissional/jurídica antes de dados reais. Dados de saúde são dados pessoais sensíveis.

## 8. Plano de implementação

| Fase | Entrega | Critério de conclusão |
|---|---|---|
| A — Arquitetura | Modelo de dados, papéis, fluxos e ameaças | Fluxos aluno/profissional/instituição aprovados |
| B — Infraestrutura | Projeto backend de desenvolvimento e migrations | Segredos protegidos; ambiente isolado |
| C — Identidade | Login, recuperação, sessão e memberships | Testes dos três papéis aprovados |
| D — API e RLS | Perfil, anamnese e revisão | Testes negativos de isolamento aprovados |
| E — Avaliações | CRUD, revisões e histórico | Metadados e autoria validados no servidor |
| F — Migração | Importador local com prévia e relatório | Reconciliação de dados e rollback testados |
| G — Produção | Segurança, privacidade, operação e publicação | Aprovação explícita e checklist integral concluído |

## 9. Decisões ainda pendentes

1. Confirmar provedor: Supabase (recomendado como candidato) ou outro PostgreSQL gerenciado.
2. Definir se o produto começa com uma única instituição ou já nasce multi-instituição.
3. Definir como o aluno entra na instituição: convite, código temporário ou vínculo aprovado por profissional.
4. Definir quais profissionais podem visualizar cada aluno e como o vínculo é encerrado.
5. Aprovar textos de consentimento, finalidades, retenção e responsáveis pelo tratamento.
6. Definir se imagens posturais serão armazenadas futuramente e por quanto tempo.

Até essas decisões serem tomadas, não criar credenciais, não conectar banco remoto e não habilitar dados reais.

## 10. Critério de liberação

A plataforma só deve sair do modo demonstrativo quando autenticação, autorização, isolamento multi-instituição, auditoria no servidor, backup/restauração, política de privacidade, revisão LGPD, testes de segurança e validação dos fluxos estiverem concluídos. Um workflow verde ou a existência de RLS, isoladamente, não comprova segurança.
