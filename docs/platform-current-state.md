# Estado funcional da plataforma — POSTURE_ANALYSIS

## O que está disponível no MVP publicado

- Cadastro e edição de alunos.
- Registro manual de avaliações posturais e cardiorrespiratórias.
- Módulo de composição corporal com Jackson & Pollock (3 e 7 dobras), Durnin & Womersley (4 dobras), conversão de Siri e registro contextualizado de bioimpedância.
- Histórico integrado por aluno.
- Exportação e importação de backup JSON no navegador.
- Relatório imprimível de uma avaliação e relatório consolidado do histórico do aluno.
- Painel de evolução que só agrupa séries identificadas pelo mesmo tipo de teste/origem ou pela mesma equação de dobras/equipamento de bioimpedância. A interface avisa que a comparação ainda depende da padronização real do protocolo.

## Limites científicos e técnicos

- Resultados de dobras são estimativas derivadas de equações e da conversão de Siri; não são medidas diretas.
- Resultados de bioimpedância são valores estimados pelo equipamento. As verificações de consistência são aritméticas/descritivas, sem limiares clínicos universais.
- O painel de evolução não demonstra validade longitudinal: agrupar método e origem é apenas um filtro mínimo. O profissional ainda deve confirmar equipamento, protocolo, avaliador, preparação, condições ambientais e qualidade das medidas.
- O módulo cardiorrespiratório registra valores e origens, mas ainda não executa equações de VO₂ nem processa arquivos brutos de analisadores metabólicos.
- O módulo postural atual é registro manual na aplicação integrada; não deve ser confundido com uma análise anatômica validada.
- A interpretação de bioimpedância é baseada em regras transparentes. Não existe conexão com IA generativa nesta versão.

## Privacidade e uso

Esta publicação é um protótipo demonstrativo. Os dados ficam no armazenamento local do navegador e não são sincronizados entre dispositivos ou profissionais. Não inserir dados pessoais ou de saúde reais. Antes de qualquer operação real são necessários, no mínimo, autenticação, autorização por função/equipe, banco de dados seguro, criptografia, trilha de auditoria, política de retenção e descarte, backups testados, gestão de incidentes e revisão de conformidade com a LGPD.

## Testes automatizados

O workflow **Platform regression tests** executa os testes das equações de composição e a verificação sintática/estrutural do JavaScript do aplicativo integrado. Um teste automatizado aprovado não substitui validação científica externa, teste de usabilidade ou avaliação de segurança.


## Rastreabilidade dos registros — desenvolvimento

Nos formulários da branch de desenvolvimento, a identificação do profissional responsável passou a ser obrigatória nos registros posturais, cardiorrespiratórios, de dobras cutâneas e de bioimpedância. O nome é armazenado junto ao registro e exibido nos detalhes/relatório da avaliação. Isso melhora a rastreabilidade básica, mas não equivale a autenticação: o nome digitado não comprova a identidade de quem registrou, não gera assinatura eletrônica e não cria trilha de auditoria inviolável.

Campos de protocolo, equipamento, modelo, tecnologia, configuração e condições de coleta continuam dependentes do preenchimento do profissional. Quando esses metadados não estão presentes, a comparação longitudinal correspondente é bloqueada ou deve ser interpretada com cautela; a ausência de um campo não deve ser tratada como equivalência metodológica.

## Jornada do aluno — desenvolvimento

Foi criada em branch separada uma jornada demonstrativa de cadastro, anamnese contextual e direcionamento por objetivos. Ao concluir, o perfil e as respostas são gravados no armazenamento local compartilhado com o painel profissional no mesmo navegador e origem; o aluno pode concluir o cadastro sem inserir resultados. Não há envio para servidor, autenticação ou sincronização entre dispositivos. A jornada não faz triagem clínica validada, não calcula aptidão e não libera testes de esforço. Ver [matriz de anamnese e direcionamento](student-intake-routing-matrix.md). A funcionalidade aguarda revisão e não integra a versão principal publicada.

## Controle de qualidade dos registros — desenvolvimento

Antes de salvar, os formulários apresentam uma confirmação quando identificam avisos metodológicos. No módulo postural, os avisos consideram protocolo/método, descrição das limitações técnicas e presença de medidas quantitativas. No cardiorrespiratório, consideram resultado numérico, protocolo/versão, equipamento no CPET direto e descrição das condições do teste. Em dobras cutâneas, consideram observações técnicas e massa corporal para estimativas de compartimentos em quilogramas. Na bioimpedância, consideram modelo, tecnologia, configuração, sexo/equação e condições pré-teste.

Esses itens são avisos, não erros impeditivos: o profissional pode retornar ao formulário ou confirmar o salvamento. As respostas ficam armazenadas em `data.qualityWarnings` e são exibidas no histórico e nos relatórios individuais/consolidados. A ausência de avisos significa apenas que esta lista de verificações não encontrou pendências; não certifica precisão, validade, padronização, segurança clínica ou qualidade efetiva da coleta. Registros anteriores à implementação podem não conter essa informação.

## Painel de qualidade por aluno — desenvolvimento

O perfil do aluno passou a apresentar um resumo documental das avaliações vinculadas: total de registros, registros com avisos salvos, quantidade de avisos, registros antigos sem metadados de checagem e distribuição dos avisos por modalidade. Cada pendência permite abrir diretamente os detalhes da avaliação correspondente. O painel não atribui pontuação ou classificação de risco e não declara que registros sem avisos sejam válidos; ele apenas organiza os alertas gerados pelo checklist pré-salvamento. Registros antigos sem o campo de checagem são identificados separadamente, sem serem classificados como aprovados ou reprovados.

## Edição de avaliações e histórico de alterações — desenvolvimento

No perfil do aluno, cada avaliação permite editar título, data/hora, origem, resumo e dados técnicos em campos organizados por modalidade. O editor apresenta rótulos em português para os dados posturais, cardiorrespiratórios e de composição corporal; listas de dobras são editadas por valores separados por vírgula e avisos de qualidade, um por linha. Campos adicionais já existentes são preservados, mesmo quando não possuem um rótulo específico. A gravação exige o nome do profissional responsável pela alteração e preserva uma cópia do estado anterior em `changeHistory`, com data/hora e responsável. O histórico permite expandir cada alteração e consultar os dados da versão anterior. A versão anterior é mantida no armazenamento local do navegador e acompanha a exportação de backup. A edição não altera o aluno vinculado nem a modalidade do registro.

Limitações importantes: esse histórico é funcional, mas não é uma trilha de auditoria inviolável. Como os dados ficam em localStorage, podem ser alterados ou apagados no próprio navegador; não há autenticação, identidade verificada, assinatura eletrônica, sincronização entre dispositivos nem controle de permissões. A edição dos dados técnicos não exige manipulação direta de JSON. A validação de cada campo continua limitada ao tipo de dado e à estrutura básica do formulário; o profissional deve conferir os valores e unidades antes de salvar. Antes de uso com dados reais, será necessário backend com autenticação, autorização e auditoria no servidor.

O histórico também permite restaurar uma versão anterior. A restauração exige identificação nominal do profissional e confirmação explícita; o estado que estava ativo é arquivado antes de substituir os campos editáveis. A identificação nominal continua sem verificação de identidade e o histórico permanece modificável no armazenamento local.

A revisão profissional da anamnese exige o nome do responsável em qualquer mudança de situação e mantém as revisões anteriores com data, situação, responsável, protocolos considerados e observações. O histórico é uma trilha documental local e editável, não uma auditoria inviolável nem verificação de identidade.

A edição administrativa do aluno preserva os campos de perfil, anamnese e revisão profissional já vinculados ao cadastro. A atualização altera apenas os dados administrativos editáveis e evita apagar respostas recebidas na jornada do aluno.
