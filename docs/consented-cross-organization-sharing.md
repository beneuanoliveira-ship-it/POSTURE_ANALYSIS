# Compartilhamento de histórico entre organizações — política v1

Status: decisão de produto aprovada; especificação de segurança para implementação. Não habilita compartilhamento em produção.

## Objetivo e princípio
O aluno pode autorizar uma organização destinatária a consultar parte ou todo o histórico de avaliações produzido por outra organização. O compartilhamento é sempre direcional, explícito, limitado por finalidade, categorias de dados e prazo, revogável e auditável. Não existe acesso por padrão, por pertencer à mesma rede, por conhecer o aluno ou por ter o mesmo profissional.

## Modelo recomendado: identidade do aluno + vínculos organizacionais
- Manter uma identidade canônica do aluno (Student) independente de uma organização específica.
- Criar StudentOrganizationLink para representar o vínculo do aluno com cada organização. O vínculo informa qual organização mantém o cadastro local, o estado do vínculo e datas; não duplica a identidade global.
- Cada avaliação pertence à organização que a realizou e ao aluno canônico. Uma chave estrangeira composta garante que a organização tenha vínculo válido com aquele aluno.
- Compartilhamento não transfere propriedade da avaliação nem cria cópia automática. A organização de origem continua responsável pelo registro original.
- A organização destinatária pode consultar somente avaliações e categorias cobertas pela autorização. Para registrar nova avaliação, usa seu próprio vínculo organizacional; a avaliação fica sob responsabilidade da organização que a realizou.
- O acesso de volta não é automático. Se a organização destinatária quiser compartilhar suas avaliações com a organização original, é necessária uma autorização direcional própria.

## Registro de autorização
Entidade StudentDataSharingAuthorization, com no mínimo:
- id UUID; student_id; source_organization_id; recipient_organization_id.
- status: PENDING, ACTIVE, REVOKED, EXPIRED, DENIED.
- purpose: finalidade específica em linguagem clara, não apenas 'uso geral'.
- data_categories: lista controlada (POSTURAL, BODY_COMPOSITION, CARDIORESPIRATORY, IDENTIFICATION, REPORTS), sem escopos livres enviados pelo cliente.
- permission_scope: READ_SUMMARY ou READ_DETAILED; exportação/download desabilitados no v1.
- granted_by_type: STUDENT, LEGAL_GUARDIAN ou LEGALLY_AUTHORIZED_REPRESENTATIVE.
- granted_at, valid_from, expires_at, revoked_at, created_at; a validade deve ser limitada e nunca indefinida.
- consent_text_version e authorization_policy_version para demonstrar exatamente o que foi apresentado.
- evidence_reference para comprovante armazenado em repositório privado, com controle de acesso e integridade; não guardar documentos em bucket público nem em logs.
- created_by_user_id e audit_event_id para rastrear o operador que registrou o processo.

Uma autorização só fica ACTIVE depois que o fluxo de confirmação estiver completo e a evidência tiver sido registrada. Não aceitar apenas um booleano enviado pelo navegador ou uma caixa pré-marcada. O registro de autorização não substitui a análise da base legal, transparência e demais obrigações da LGPD.

## Fluxo de autorização
1. Profissional da organização de origem inicia convite, selecionando a organização destinatária, finalidade, categorias e nível de detalhe.
2. A plataforma apresenta ao aluno ou representante uma explicação clara: quem receberá os dados, quais dados, para qual finalidade, por quanto tempo, como revogar e como exercer direitos.
3. A identidade/autoridade de quem autoriza é verificada por procedimento proporcional ao risco. Se houver representante, registrar o tipo de representação e a evidência necessária, sem coletar dados excessivos.
4. A autorização é confirmada por ação afirmativa e inequívoca; registrar versão do texto, instante, ator, método e evidência.
5. A organização destinatária aceita o convite por usuário com papel autorizado. Até essa aceitação, nenhum dado é exposto.
6. A API ativa o grant apenas após validar ambas as organizações, os vínculos do aluno, escopo, prazo e evidência.
7. Cada consulta confere autorização ativa, validade, categoria, escopo e papel do usuário destinatário em tempo real.

## Revogação e expiração
- O aluno ou representante pode revogar a qualquer momento por canal acessível.
- Revogação bloqueia novas consultas imediatamente, invalida sessões/cache de compartilhamento e registra evento de auditoria.
- Expiração bloqueia acesso automaticamente.
- Não apagar nem reescrever avaliações originais ou trilha de auditoria ao revogar.
- Não presumir que revogação apaga cópias já legitimamente exportadas; por isso exportação/download fica desabilitada no v1. A política de tratamento de cópias e obrigações de retenção deve ser definida antes de habilitar exportações.
- Alterar finalidade, organização destinatária, categorias ou nível de detalhe exige nova autorização, não atualização silenciosa do grant existente.

## Permissões e limites no v1
- Acesso de leitura apenas; destinatário não edita, corrige, arquiva ou exclui avaliação de outra organização.
- READ_SUMMARY entrega apenas resumo minimizado e indicadores autorizados.
- READ_DETAILED entrega campos detalhados apenas das categorias autorizadas, sem anexos brutos por padrão.
- Exportação, download em lote, compartilhamento com terceiros e uso para treinamento de IA são proibidos no v1.
- Anexos/imagens posturais e arquivos brutos são categorias de maior risco e permanecem bloqueados por padrão; exigem categoria e autorização específica numa versão futura.
- Não expor dados de uma organização em busca global, autocomplete, notificações, logs ou mensagens de erro.

## Regras de segurança obrigatórias
1. Verificar identidade autenticada e membership ACTIVE do usuário na organização destinatária em toda requisição.
2. Validar no servidor autorização ACTIVE, janela temporal, source/recipient org, aluno, categoria e escopo; não confiar em organization_id, student_id ou scope enviados pelo cliente.
3. Aplicar autorização no nível da consulta/serviço e, quando possível, PostgreSQL Row-Level Security como defesa em profundidade; nunca usar RLS como substituto da autorização da aplicação.
4. Usar chaves estrangeiras compostas para garantir consistência entre aluno, vínculo organizacional, avaliação e organização de origem.
5. Consultas multi-organização devem ser explicitamente autorizadas e limitadas aos registros compartilhados; evitar endpoints genéricos que removam o filtro de tenant.
6. Cache deve ser segregado por usuário, organização, aluno e grant; revogação deve invalidar cache e tokens de acesso relacionados.
7. Auditoria append-only para criação, confirmação, aceitação, consulta sensível, revogação, expiração e tentativa negada. Logs não devem conter valores de saúde, tokens, documentos ou payloads completos.
8. Rate limit, alertas para consultas anormais e proteção contra enumeração de IDs.
9. Testes negativos obrigatórios: outro aluno, outra organização, grant revogado, expirado, pendente, categoria não autorizada, papel insuficiente, exportação bloqueada e tentativa de alterar dados de origem.

## LGPD e governança
Dados de saúde e avaliações podem constituir dados pessoais sensíveis. A autorização do aluno deve ser tratada como um mecanismo de controle e transparência do produto, não como declaração automática de que consentimento é sempre a base legal apropriada. A organização controladora deve definir e documentar base legal, finalidade, necessidade, transparência, retenção, direitos do titular, operadores e responsabilidades com apoio jurídico/encarregado quando aplicável.

## Critérios de aceite para liberar a função
- Nenhum acesso cross-org sem autorização ativa e aceitação da organização destinatária.
- Revogação bloqueia o acesso em todas as rotas e invalida caches.
- O destinatário não altera nem exclui dados de origem.
- Testes automatizados cobrem cenários positivos e negativos listados acima.
- Evidências ficam em armazenamento privado, com hash/integridade e acesso restrito.
- Auditoria registra quem, quando, de qual organização, qual aluno, qual escopo e qual ação, sem replicar conteúdo sensível.
- Revisão de segurança e LGPD concluída antes de produção.

## Fases de implementação
1. Modelar Student canônico, StudentOrganizationLink, StudentDataSharingAuthorization e AuditEvent.
2. Criar endpoints de convite, confirmação, aceitação, consulta autorizada e revogação.
3. Implementar autorização centralizada e isolamento de consultas; adicionar RLS após testes de integração.
4. Adicionar testes de integração com duas organizações e casos de revogação/expiração.
5. Habilitar apenas leitura na interface, com selo claro de organização de origem e status da autorização.
6. Manter exportação e anexos desativados até revisão específica.