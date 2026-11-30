# Relatórios e acompanhamento longitudinal — composição corporal

## Relatório individual
O módulo permite imprimir um relatório por avaliação, com identificação do aluno, data, método, origem do resultado, dados registrados e observações técnicas.

- **Dobras cutâneas:** apresenta equação selecionada, sexo utilizado pela equação, idade, valores de dobras, soma, densidade corporal e percentual estimado. Massa de gordura e massa livre de gordura são exibidas apenas quando calculáveis a partir da massa corporal informada.
- **Bioimpedância:** apresenta equipamento/modelo, tecnologia, configuração, variáveis informadas, condições pré-teste e observações.

O relatório é aberto em uma janela própria e utiliza a função de impressão do navegador; o usuário pode selecionar uma impressora ou salvar como PDF.

## Evolução longitudinal
A visualização filtra por aluno e agrupa percentuais por método/equação ou por equipamento/modelo. Não são unidos em uma mesma série resultados de dobras cutâneas e bioimpedância, nem resultados de equipamentos diferentes.

A variação entre o primeiro e o último registro é apresentada em pontos percentuais, com aviso de que a diferença observada não comprova mudança real isoladamente. A interpretação deve considerar erro técnico, condições pré-teste, protocolo, população e comparabilidade.

## Limitações atuais
- Dados permanecem no armazenamento local do navegador e não são sincronizados entre profissionais/dispositivos.
- O relatório é uma impressão HTML, não um PDF assinado ou documento clínico validado.
- A série longitudinal é descritiva; não estima erro típico, mudança mínima detectável ou significância estatística.
- Não há integração de IA generativa. As verificações atuais são regras transparentes e determinísticas.
- Não utilizar dados pessoais/de saúde reais nesta versão demonstrativa. Autenticação, autorização, trilha de auditoria, armazenamento seguro, retenção e controles LGPD são pré-requisitos para operação.

## Verificação automatizada
O workflow `.github/workflows/composition-tests.yml` executa testes de regressão em Node.js para as equações de dobras, verificações de bioimpedância e agrupamento longitudinal. O status deve ser consultado no GitHub Actions; não considerar testes aprovados sem execução concluída com sucesso.
