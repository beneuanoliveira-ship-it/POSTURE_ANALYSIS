# Auditoria da fundação técnica — POSTURE_ANALYSIS

Data: 2026-11-30
Base revisada: PR #1 — `foundation/phase-1`
Commit revisado: `c786426dfd527a2f6cfde209f8160c8b83dcd7fd`

## Escopo

Revisão estática da proposta inicial de backend, modelos SQLAlchemy, migração Alembic, configuração, Docker Compose e CI. Esta auditoria não equivale a pentest, validação de produção ou auditoria jurídica da LGPD.

## Conclusão

A proposta é um ponto de partida tecnicamente aproveitável, mas não deve ser integrada como arquitetura definitiva antes de resolver os itens críticos abaixo.

## Pontos positivos aproveitáveis

- FastAPI como framework inicial da API.
- PostgreSQL e SQLAlchemy.
- Alembic para versionamento de esquema.
- UUIDs como identificadores.
- Campos iniciais de modalidade, estado e origem de resultado.
- Configuração por ambiente e CI com smoke tests.
- API separa liveness de readiness.

## Achados e decisões necessárias

### A-01 — Multi-tenancy e organizações ausentes (crítico)

O modelo não contém organização, equipe, vínculo profissional-organização ou associação de alunos a uma organização. O relacionamento direto entre avaliação, aluno e profissional não define isolamento de dados entre clientes.

**Recomendação:** modelar organizações (tenant), membros com papéis, vínculos de alunos à organização e política explícita de compartilhamento. A autorização deve ser aplicada no servidor em todas as consultas e operações, não apenas na interface.

### A-02 — Acesso e identidade não implementados (crítico)

A tabela professionals é um cadastro de perfil, não uma identidade autenticável. Não há usuários, credenciais, sessões/tokens, recuperação de conta ou autorização.

**Recomendação:** separar identidade/autenticação do perfil profissional e definir papéis e permissões antes de expor endpoints de dados.

### A-03 — Modalidade de composição corporal ausente (crítico)

AssessmentModality e a migração incluem apenas POSTURAL e CARDIORESPIRATORY. A composição corporal já existe no produto e precisa integrar o modelo longitudinal.

**Recomendação:** incluir BODY_COMPOSITION, mantendo possibilidade de novas modalidades sem ambiguidade.

### A-04 — Origem do resultado modelada no nível errado (crítico)

Uma avaliação pode conter medidas observadas, cálculos derivados e estimativas simultaneamente. O campo result_origin no nível da avaliação não representa essa mistura.

**Recomendação:** registrar origem, unidade, valor, método, fórmula/versão e proveniência por resultado ou observação. A avaliação deve agrupar esses resultados.

### A-05 — JSONB sem contrato científico versionado (crítico)

results e source_metadata são JSONB genéricos sem schema versionado, validação de unidade, identificador de método ou contrato de proveniência.

**Recomendação:** manter flexibilidade apenas onde necessário, com schemas Pydantic versionados e validação por modalidade. Preservar dados brutos, derivados e estimados separadamente e registrar software/equação/protocolo/versão.

### A-06 — Dados pessoais e ciclo de vida sem governança (crítico)

Students contém data de nascimento e notas livres; não há finalidade, base legal/consentimento quando aplicável, política de retenção, correção, exportação, descarte, anonimização ou trilha de acesso.

**Recomendação:** minimização de dados, política de retenção e descarte, direitos dos titulares, registro de operações, controle de acesso, gestão de incidentes e revisão especializada de conformidade LGPD antes de uso real. Não inserir dados reais no protótipo atual.

### A-07 — Integridade e auditoria insuficientes (alto)

Não há created_by/updated_by, histórico de alterações, justificativa de anulação, timestamps de conclusão/revisão ou trilha imutável de auditoria. O status VOIDED existe, mas sem metadados que expliquem a transição.

**Recomendação:** eventos de auditoria e transições de estado explícitas; preservar avaliações finalizadas e corrigir por nova versão/retificação rastreável, não sobrescrever silenciosamente.

### A-08 — Migrações acopladas à inicialização da API (alto)

O Dockerfile executa alembic upgrade head no CMD antes do Uvicorn. Isso acopla migração e inicialização e pode gerar concorrência em múltiplas réplicas.

**Recomendação:** executar migrações como etapa/job controlado de implantação, com backup e estratégia de compatibilidade/rollback.

### A-09 — Índice/constraint de e-mail duplicado (médio)

A migração cria UniqueConstraint em professionals.email e também índice único separado. Isso é redundante.

**Recomendação:** manter uma única estrutura de unicidade, alinhada ao metadata SQLAlchemy e à estratégia de normalização de e-mail.

### A-10 — Escalabilidade e domínio incompletos (alto)

Não há campos de tenant, status de vínculo, arquivamento, identificador externo, fonte do cadastro ou política de duplicidade de alunos. O nome não é chave de identidade confiável.

**Recomendação:** definir matching assistido por identificadores mínimos e regras de duplicidade; evitar merge automático baseado apenas em nome/data de nascimento.

### A-11 — CI insuficiente para segurança e domínio (alto)

Os smoke tests verificam inicialização, readiness e OpenAPI, mas não testam autorização, isolamento entre organizações, migrações reversíveis, integridade referencial, validação de payload ou exposição de dados.

**Recomendação:** adicionar testes de domínio, migração em banco limpo, autorização multi-tenant, validação e regressão de API antes de conectar frontend.

### A-12 — CORS e configuração de ambiente (médio)

A lista de origens é configurável e limitada por padrão ao localhost, o que é adequado ao desenvolvimento. Ainda não existe configuração de produção nem validação que impeça origens permissivas por engano.

**Recomendação:** validar configuração por ambiente e bloquear configurações inseguras em produção.

## Proposta de domínio-alvo (a validar antes de implementar)

- Organization
- User / Identity
- ProfessionalProfile
- OrganizationMembership (papel e estado)
- Student
- StudentOrganizationLink (vínculo, origem e status)
- Assessment
- AssessmentResult (valor, unidade, origem, método, versão, qualidade e proveniência)
- Protocol / Equation / Equipment (catálogos versionados quando aplicável)
- AuditEvent
- Consent/LegalBasis records, conforme finalidade e revisão jurídica

## Princípios científicos e de dados

1. Não confundir medida direta, cálculo derivado e estimativa.
2. Não misturar protocolos ou equipamentos incompatíveis em séries longitudinais.
3. Preservar dados brutos e os parâmetros usados para derivar resultados.
4. Cada resultado deve carregar unidade e proveniência.
5. IA não é fonte de medição nem substitui equações determinísticas ou validação profissional.
6. Nenhum dado real de aluno deve entrar no ambiente demonstrativo atual.

## Ordem recomendada

1. Decidir organização, propriedade do cadastro e compartilhamento de alunos.
2. Desenhar ERD e matriz de permissões.
3. Revisar esquema e migrações em branch isolada.
4. Implementar autenticação e autorização multi-tenant.
5. Adicionar trilha de auditoria, privacidade e ciclo de vida.
6. Só então criar CRUD e conectar os módulos.
