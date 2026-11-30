# Matriz inicial de anamnese e direcionamento — POSTURE_ANALYSIS

## Finalidade e status

Documento de desenho funcional para a jornada do aluno. Define quais informações contextuais são coletadas no protótipo, como os objetivos são encaminhados aos módulos e quais limites impedem recomendações automáticas de testes.

**Status: proposta inicial para revisão científica e profissional.** Não é protocolo de triagem clínica, instrumento validado, autorização para exercício ou substituto de avaliação profissional.

## 1. Princípios

1. Coletar apenas o necessário para orientar a conversa inicial e contextualizar uma avaliação.
2. Distinguir objetivo declarado pelo aluno de indicação técnica de teste.
3. Não inferir diagnóstico, risco clínico ou aptidão a partir de respostas isoladas.
4. Sintomas, condições de saúde, lesões e outras situações de atenção exigem revisão individual; o software não concede liberação.
5. Não criar pontos de corte, classificações ou equações sem fonte primária, população-alvo e validação documentadas.
6. Registrar futuramente a versão do questionário, data, responsável e proveniência das informações.
7. A beta pública não deve receber dados pessoais ou de saúde reais.

## 2. Campos do protótipo

| Domínio | Campo | Uso previsto | Limite |
|---|---|---|---|
| Perfil | Idade e sexo de referência | Contextualizar equações/tabelas quando o protocolo exigir | Não selecionar automaticamente norma sem conferir população |
| Perfil | Massa e estatura | Contexto opcional | Não inferir diagnóstico antropométrico |
| Atividade | Frequência, duração, modalidade e experiência | Descrever exposição habitual ao exercício | Não equivale a avaliação de aptidão |
| Rotina | Sono habitual e característica geral da rotina | Contexto descritivo | Não gera pontuação de saúde |
| Triagem | Condições/sintomas que merecem atenção | Sinalizar revisão profissional antes de esforço | Não diagnostica nem libera teste |
| Objetivos | Cardiorrespiratório, composição corporal, postura/movimento, aptidão geral e evolução | Organizar a conversa e os módulos de interesse | Objetivo não é indicação clínica |

## 3. Direcionamento conservador

| Objetivo declarado | Possível módulo | Pré-condição / revisão |
|---|---|---|
| Condicionamento cardiorrespiratório | Módulo cardiorrespiratório | Profissional escolhe protocolo após verificar critérios, experiência, sintomas e condições de realização |
| Composição corporal | Módulo de composição corporal | Identificar método, equipamento, equação, população e limitações; não misturar métodos como se fossem equivalentes |
| Postura e movimento | Módulo postural | Definir protocolo, vistas, posicionamento e profissional responsável; observação não equivale a diagnóstico |
| Acompanhamento | Histórico longitudinal | Comparar somente medidas obtidas sob métodos e condições suficientemente padronizados |
| Aptidão geral | Conversa inicial e seleção profissional | Não existe bateria universal inferível apenas pelo objetivo |

### Testes cardiorrespiratórios

Cooper, Rockport e outros testes aparecem como possibilidades de protocolo, não como prescrição automática. A escolha depende da população para a qual o teste foi desenvolvido, capacidade de execução, critérios de interrupção, ambiente, equipamento, supervisão e revisão de segurança. A interface atual não calcula VO₂ e não autoriza teste de esforço.

## 4. Situações que interrompem o direcionamento automático

Quando o aluno assinala condição cardiovascular conhecida, orientação para evitar esforço, pressão não controlada, sintomas durante esforço, lesão/limitação atual ou outra situação relevante:

- exibir aviso claro;
- não sugerir um teste de esforço específico;
- encaminhar para avaliação individual por profissional habilitado e orientação de saúde quando indicada;
- não classificar a pessoa como apta/inapta;
- não transformar ausência de marcação em atestado de baixo risco.

A opção “nenhuma dessas situações” deve ser exclusiva. Resposta ausente não pode ser interpretada como negativa.

## 5. Dados e privacidade

A anamnese pode conter dados pessoais sensíveis. Antes de habilitar coleta real, implementar autenticação, autorização por função, consentimento e finalidade documentados, minimização, criptografia, trilha de auditoria, política de retenção e descarte, backups testados, resposta a incidentes e revisão jurídica/técnica da LGPD. Não armazenar respostas de saúde no navegador ou em serviços analíticos de terceiros sem avaliação formal.

## 6. Pendências para validação

- Revisão do questionário por profissional de saúde/medicina do esporte e responsável técnico.
- Definição formal de público-alvo e faixa etária.
- Inclusão de fontes primárias para critérios específicos de cada teste.
- Avaliação de compreensão, acessibilidade e tempo de preenchimento com usuários.
- Definição de fluxo de consentimento e compartilhamento entre aluno e profissional.
- Versionamento do instrumento e plano de validação antes de qualquer uso científico/operacional.

## 7. Referências e proveniência

Este documento registra a lógica conservadora do protótipo e os limites já documentados no estado funcional da plataforma. Não introduz limiares clínicos nem declara validação de instrumentos. Cada protocolo futuro deverá receber sua própria ficha de evidência com referência primária, amostra, população, procedimentos, critérios de interrupção e limitações.

## 8. Contrato de registro demonstrativo de resultados

A jornada experimental grava os resultados no mesmo esquema local `posture_analysis_mvp_v1` utilizado pelo painel profissional, para permitir que registros de teste apareçam no histórico integrado quando acessados no mesmo navegador.

- Perfil: identificador, nome fictício e objeto adicional `profile` com dados contextuais e respostas da anamnese.
- Avaliação: `studentId`, modalidade (`cardio`, `composition`, `postural`), título, data, origem explícita como resultado informado pelo aluno, resumo e `data`.
- Campos específicos mantêm unidades e proveniência. Cooper armazena distância informada e calcula apenas ritmo/velocidade médios aritméticos a partir dos 12 minutos; não estima VO₂ nem classifica desempenho.
- Composição corporal mantém separados peso, percentual de gordura, massa muscular, unidade e método declarado. Não recalcula nem atribui faixa normativa.
- Postura aceita apenas transcrição de observações recebidas; não emite interpretação diagnóstica.
- O relatório identifica que os dados foram informados pelo aluno e não verificados.

**Limite crítico:** esse compartilhamento é apenas local, no mesmo navegador e origem web. Não sincroniza entre dispositivos nem transmite ao profissional. A persistência local da beta não é adequada para dados pessoais/sensíveis reais. A migração para servidor exige autenticação, autorização e consentimento, validação de schema no backend e revisão LGPD.
