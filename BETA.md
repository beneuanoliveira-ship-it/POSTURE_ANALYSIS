# POSTURE_ANALYSIS — Beta 0.1

## O que esta beta permite testar

- Cadastro e edição de perfis demonstrativos de alunos.
- Registro manual de observações posturais.
- Registro de dados cardiorrespiratórios informados pelo avaliador.
- Módulo de composição corporal com equações e registros identificados no próprio módulo.
- Histórico local por perfil, relatórios para impressão e evolução quando houver registros comparáveis.
- Exportação e importação de backup JSON.

## Limites importantes

Esta é uma versão beta demonstrativa, publicada como site estático. Não há autenticação, banco de dados remoto, sincronização entre dispositivos, compartilhamento entre organizações, controle de acesso por perfil ou armazenamento seguro no servidor. Os registros permanecem no armazenamento local do navegador/dispositivo.

**Use somente dados fictícios.** Não insira nomes reais, datas de nascimento, imagens, resultados identificáveis ou qualquer dado pessoal/sensível de alunos. Não use os relatórios para diagnóstico ou decisões clínicas.

Os módulos postural e cardiorrespiratório registram informações inseridas pelo avaliador; não fazem diagnóstico automático. As estimativas de composição corporal dependem da equação, protocolo, equipamento e população de referência.

## Como testar

1. Abra https://beneuanoliveira-ship-it.github.io/POSTURE_ANALYSIS/.
2. Selecione **Experimentar a beta**.
3. Cadastre um perfil fictício.
4. Registre uma avaliação de demonstração em cada módulo disponível.
5. Abra o histórico do perfil e gere um relatório de impressão.
6. Teste a exportação de backup JSON.
7. Se necessário, importe o backup no mesmo navegador ou em outro dispositivo.
8. Use **Limpar dados locais** para apagar os registros de teste daquele navegador.

## Armazenamento e backup

Os dados ficam no armazenamento local do navegador. Limpar os dados do site, trocar de navegador ou dispositivo pode tornar os registros indisponíveis. Exporte um backup antes de limpar os dados. O arquivo JSON exportado também pode conter os dados inseridos; mantenha-o apenas em local seguro e use dados fictícios nesta beta.

## O que ainda não está liberado

- Login e recuperação de senha.
- Cadastro multiusuário e multi-instituição.
- Sincronização em nuvem e histórico compartilhado com consentimento.
- Integração da API/backend com a interface.
- Armazenamento de imagens e documentos com controle de acesso.
- Uso operacional com dados reais de saúde.

A beta não representa liberação para produção. A ativação de dados reais depende da conclusão e revisão de segurança, privacidade, LGPD, autenticação, autorização, infraestrutura e testes.


## Jornada demonstrativa do aluno (em revisão)

A branch de desenvolvimento inclui uma página separada de cadastro e anamnese inicial (`aluno.html`) com perguntas de rotina/atividade, triagem de situações que exigem revisão profissional e seleção de objetivos. O direcionamento é educativo e não libera testes nem constitui triagem clínica validada.

A página grava o perfil e a anamnese no armazenamento local compartilhado com o painel profissional quando ambos são abertos na mesma origem e navegador. O aluno pode concluir o cadastro sem registrar resultados. Não há autenticação, envio ao servidor ou sincronização entre dispositivos. Cadastros feitos novamente geram novos perfis locais; o sistema não identifica pessoas por nome. Use somente dados fictícios. A matriz de desenho e as pendências de validação estão em [docs/student-intake-routing-matrix.md](docs/student-intake-routing-matrix.md). A jornada ainda não está disponível na versão principal enquanto a revisão desta alteração não for concluída.
