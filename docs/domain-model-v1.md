# Modelo de domínio v1 — POSTURE_ANALYSIS

Status: proposta técnica para revisão. Não habilita armazenamento de dados reais.

## Objetivo
Definir uma base única para os módulos postural, composição corporal e cardiorrespiratório, preservando o histórico longitudinal do aluno e o isolamento entre organizações.

## Premissas adotadas
- Um profissional pode atuar em mais de uma organização.
- Uma organização pode ter vários profissionais, com papéis diferentes.
- O mesmo profissional só acessa alunos de organizações distintas por vínculo explícito em cada organização.
- Um aluno pertence a uma organização no primeiro corte do produto. Compartilhamento entre organizações não será automático; se necessário, será fluxo explícito, consentido e auditável.
- O usuário autenticado é uma identidade de acesso; o profissional é um perfil de atuação. Nem todo usuário precisa ser profissional.
- O banco é a fonte persistente; o navegador não será fonte de verdade para dados de avaliação.

## Entidades e relações

### User
Identidade de autenticação, identificada por UUID e referência do provedor de identidade (identity_provider + provider_subject). E-mail normalizado pode ser usado para contato, mas não deve ser identificador primário de autorização. Credenciais/senhas não serão armazenadas nesta aplicação se a autenticação for delegada a um provedor.

### Organization
Espaço de trabalho/tenant (academia, clínica, escola, equipe). Todas as consultas a dados de alunos e avaliações devem ser escopadas por organization_id.

### OrganizationMembership
Vínculo entre usuário e organização, com papel (OWNER, ADMIN, PROFESSIONAL, ASSISTANT, READ_ONLY), estado e datas de criação/revogação. Restrição única por organização + usuário. A autorização deve verificar vínculo ativo em cada requisição.

### ProfessionalProfile
Perfil profissional associado a um usuário, com nome de exibição e campos profissionais opcionais. Não armazenar registro profissional (CREF) sem finalidade e política de validação definidas.

### Student e StudentOrganizationLink
Student representa a identidade canônica do aluno. StudentOrganizationLink representa o vínculo do aluno com cada organização e permite que cada organização mantenha sua relação operacional sem duplicar automaticamente a identidade. Campos pessoais devem ser mínimos: nome, data de nascimento opcional (preferir idade derivada apenas quando necessária), sexo biológico somente quando indispensável a uma equação e com justificativa. Não coletar CPF/endereço/telefone por padrão. Identidade do aluno não é a conta de acesso.

### Assessment
Registro de uma sessão de avaliação, ligado por chaves compostas à organização que realizou a avaliação, ao aluno canônico, ao vínculo organizacional e ao membro responsável. Modalidades de primeira classe: POSTURAL, BODY_COMPOSITION, CARDIORESPIRATORY. Estado: DRAFT, IN_REVIEW, COMPLETED, VOIDED. Guarda protocolo e versão, data/hora com fuso, avaliador, equipamento/contexto, versão do esquema de entrada e dados brutos originais. A organização destinatária pode consultar registros de outra organização somente por autorização ativa; nunca assume a propriedade nem edita o registro original. Correções em avaliações concluídas geram revisão/registro auditável.

### AssessmentResult
Um registro por variável/resultado, ligado à avaliação. Campos: código estável da variável, rótulo, valor numérico/textual/estruturado, unidade UCUM ou unidade explicitamente definida, origem (MEASURED, CALCULATED, ESTIMATED, OBSERVED, CLASSIFIED), método/equação e versão quando aplicável, equipamento/modelo quando aplicável, metadados de qualidade e referência ao resultado de origem se derivado. Uma mesma avaliação pode conter valores medidos e calculados.

### StudentDataSharingAuthorization
Autorização direcional entre organização de origem e destinatária, ligada ao aluno canônico. Registra finalidade, categorias de dados, nível de detalhe, quem autorizou (aluno/representante), versão do texto, instante, validade, revogação e referência privada da evidência. Uma autorização não é um booleano genérico e não substitui a avaliação da base legal da LGPD. A organização destinatária precisa aceitar o convite antes de qualquer acesso. No v1, o acesso é somente leitura; exportação e anexos permanecem bloqueados.

### AuditEvent
Evento append-only para ações relevantes (criação, alteração, revisão, convite, confirmação, aceitação, consulta sensível, revogação, expiração, arquivamento e mudança de permissão). Registra organização, ator, ação, tipo/ID do recurso, instante e diff mínimo. Evitar copiar dados sensíveis para o log.

## Regras de integridade obrigatórias
1. Toda avaliação pertence a uma organização e a um aluno dessa mesma organização.
2. O profissional/usuário responsável deve ter associação ativa com a organização no momento da ação.
3. Acesso cross-organization exige StudentDataSharingAuthorization ativa, não expirada, para o aluno, origem, destinatária, finalidade, categoria e escopo solicitados, além de membership ativo do usuário na organização destinatária.
4. Revogação bloqueia novas consultas imediatamente e invalida caches; não apaga avaliações originais nem auditoria.
5. A autorização é direcional: não cria acesso recíproco.
6. Leituras e escritas filtram pela organização obtida da identidade autenticada, nunca por organization_id arbitrário enviado pelo cliente sem autorização.
7. Chaves estrangeiras compostas impedem associar avaliação a aluno sem vínculo válido com o tenant.
8. Resultado derivado preserva método, versão, entradas relevantes e unidade.
9. Valores numéricos não são armazenados sem unidade quando a variável exigir unidade.
10. Dados brutos importados são preservados separadamente do resultado normalizado.
11. Avaliações concluídas não são editadas sem gerar revisão/auditoria.
12. Arquivamento não apaga a trilha de auditoria.
13. A API valida payload por modalidade e versão de esquema.

## Separação científica
- API e banco armazenam dados e proveniência; não definem equações científicas.
- Motor científico determinístico separado, com métodos identificados por nome, versão, população/protocolo aplicável, entradas, unidades, resultado e testes.
- IA generativa não calcula medidas, não preenche dados ausentes e não diagnostica. Quando adicionada, recebe dados já validados e produz interpretação rastreável, identificada como assistida por IA.
- Comparações longitudinais só são habilitadas quando modalidade, variável, unidade, protocolo, método e equipamento forem compatíveis ou houver regra explícita de harmonização validada.

## Segurança e LGPD — requisitos antes de dados reais
- Autenticação com provedor confiável; MFA para perfis administrativos quando disponível.
- Autorização por organização, papel e recurso; testes negativos entre tenants.
- TLS em trânsito, criptografia em repouso e gestão de segredos fora do repositório.
- Minimização, finalidade, base legal, transparência, canal de direitos do titular, retenção e descarte documentados.
- Backups criptografados e restauração testada.
- Auditoria protegida contra alteração por usuários comuns.
- Política de incidentes e controle de acesso operacional.
- Nenhum dado real de saúde nos ambientes de desenvolvimento/teste.

## Ordem de implementação
1. Migrar o esquema para Organization, User, Membership, ProfessionalProfile, Student, Assessment, AssessmentResult e AuditEvent.
2. Testar migração limpa, integridade de chaves compostas e isolamento multi-tenant.
3. Integrar autenticação e autorização.
4. Criar CRUD mínimo de organização, aluno e avaliação com auditoria.
5. Definir contratos versionados de payload para cada modalidade.
6. Migrar dados do localStorage somente por exportação/importação explícita, com pré-visualização, validação e confirmação.
7. Conectar interfaces ao backend após os contratos e testes.

## Decisões deliberadamente adiadas
- Provedor de autenticação: manter interface compatível com OIDC/OAuth2; escolher provedor antes de login real.
- Escopo de compartilhamento entre organizações: direcional, somente leitura, limitado por finalidade/categoria/prazo e revogável; conforme a política em docs/consented-cross-organization-sharing.md.
- Campos pessoais opcionais e retenção: definir em análise de finalidade e LGPD antes do CRUD de produção.
- Unidades e códigos de variáveis: adotar vocabulário controlado por módulo, preferencialmente UCUM para unidades, antes de publicar payloads científicos.
- Equações e classificações: cada módulo terá sua própria revisão científica e versionamento.