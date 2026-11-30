# Revisão arquitetural da fundação de dados

Status: revisão técnica inicial — não é aprovação para uso com dados reais.

## Contexto

A PR #1 (`foundation/phase-1`) introduz FastAPI, PostgreSQL, SQLAlchemy e Alembic. Ela permanece separada da versão publicada. O CI da fundação demonstra que a API sobe, que o banco responde e que o OpenAPI é servido; isso é um smoke test de infraestrutura, não uma validação de autorização, integridade longitudinal ou segurança.

## Achados que impedem a integração/produção

1. **Ausência de isolamento por organização.** O modelo não possui organização/tenant. `students` não tem proprietário organizacional e `assessments` liga aluno e profissional sem garantir que ambos pertençam ao mesmo espaço de trabalho. Com múltiplos profissionais, isso abre risco de acesso cruzado.
2. **Autenticação e autorização inexistentes.** A API não tem identidade autenticada, papéis, associação profissional-equipe ou verificação de permissão por registro. Os endpoints atuais são apenas de sistema/health, mas o modelo não deve evoluir para CRUD antes dessa camada.
3. **Modalidades incompletas.** `AssessmentModality` aceita apenas POSTURAL e CARDIORESPIRATORY. Composição corporal precisa ser uma modalidade de primeira classe, sem ser encaixada artificialmente em outra.
4. **Rastreabilidade insuficiente por resultado.** `result_origin` está no nível da avaliação, embora uma avaliação possa conter simultaneamente valores medidos, calculados e estimados. A origem, unidade, método/equação, versão, equipamento e referência precisam ser registrados por variável/resultado quando aplicável.
5. **JSONB sem contrato de validação.** `results` e `source_metadata` aceitam estrutura livre. É necessário validar payloads por modalidade e versionar o esquema, mantendo os dados brutos recebidos separados dos resultados derivados.
6. **Auditoria e ciclo de vida ausentes.** Não há trilha de alterações, autor da alteração, exclusão lógica/estado de arquivamento ou política de retenção. Não implementar exclusão física de dados de avaliação sem regra de auditoria e retenção.
7. **Dados pessoais sem política de minimização.** Data de nascimento e notas livres podem conter dados pessoais/sensíveis. Antes de CRUD real, definir finalidade, minimização, acesso, retenção, exportação e descarte compatíveis com a LGPD.
8. **Cobertura de testes limitada.** O workflow da PR #1 compila, constrói os serviços e verifica health/readiness/OpenAPI. Não testa migrações do zero e downgrade, isolamento entre organizações, autorização, integridade referencial, validação dos payloads ou concorrência.

## Direção arquitetural recomendada

- **Organização como limite de isolamento**: organização (academia, clínica, escola ou equipe) contém profissionais e alunos. Um profissional pode participar de mais de uma organização por meio de associação com papel.
- **Aluno com vínculo organizacional explícito**: avaliações devem referenciar organização, aluno e profissional; restrições e consultas devem garantir que os três vínculos sejam compatíveis.
- **Histórico longitudinal único por aluno**: avaliações posturais, composição corporal e cardiorrespiratórias associam-se ao mesmo aluno e à mesma organização, com modalidade explícita.
- **Resultados tipados e rastreáveis**: cada variável deve guardar valor, unidade, origem (medido/calculado/estimado), método/equação e versão quando aplicável, equipamento e modelo quando aplicável, protocolo/versão, instante, avaliador e metadados de qualidade. Preservar entradas originais e não sobrescrever resultados históricos.
- **Motor científico determinístico separado da IA**: cálculos e conversões devem ser reproduzíveis, versionados e testados; IA, quando introduzida, apenas interpreta dados existentes, sem inventar medidas, substituir equações ou emitir diagnóstico.
- **Segurança por padrão**: autenticação, autorização por organização/papel, validação de propriedade em cada consulta, logs de auditoria sem exposição de dados sensíveis, gestão de segredos, TLS, backups testados e política de retenção antes de dados reais.

## Sequência de implementação

1. Aprovar o modelo de organização, associação profissional, aluno e avaliação.
2. Criar migração revisada para modalidade de composição corporal e rastreabilidade por resultado.
3. Implementar autenticação e autorização multi-organização antes de endpoints de alunos/avaliações.
4. Criar contratos de entrada/saída versionados para cada modalidade.
5. Adicionar testes de migração, isolamento, autorização e integridade.
6. Integrar a interface somente depois que a API e os contratos estiverem estáveis.

## Decisões científicas e de produto ainda necessárias

Nenhuma equação, classificação ou limiar científico deve ser definido nesta camada de infraestrutura. Cada protocolo será especificado e validado no módulo correspondente. O esquema deve permitir múltiplos equipamentos e métodos sem pressupor que resultados de origens diferentes sejam diretamente comparáveis.

## Decisão

**Não mesclar a PR #1 no estado atual.** Reutilizar a ideia de API e banco PostgreSQL, mas corrigir o desenho multi-organização, as modalidades e a rastreabilidade antes de conectar os módulos ou inserir dados reais.
