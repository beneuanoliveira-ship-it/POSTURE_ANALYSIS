# Revisão científica das equações de composição corporal

## Princípios de implementação

- Cada equação deve manter identificados: autores, ano, sexo/população de desenvolvimento, faixa etária, locais anatômicos, unidade das dobras, variável estimada, equação de conversão e limitações.
- Densidade corporal estimada não é uma medida direta de percentual de gordura.
- A conversão de Siri deve ser apresentada como uma segunda etapa do cálculo, não como parte da mensuração.
- Não usar uma equação fora da população/faixa etária documentada sem justificativa e validação.
- Não apresentar faixas de classificação universais de percentual de gordura.

## Equações atualmente implementadas

### Jackson & Pollock (1978), homens

- Três dobras: peitoral, abdominal e coxa.
- Sete dobras: peitoral, axilar média, tríceps, subescapular, abdominal, supra-ilíaca e coxa.
- Amostra original masculina: adultos de 18 a 61 anos.
- A densidade corporal é estimada pela equação quadrática com soma de dobras e idade.

### Jackson, Pollock & Ward (1980), mulheres

- Três dobras: tríceps, supra-ilíaca e coxa.
- Sete dobras: peitoral, axilar média, tríceps, subescapular, supra-ilíaca, abdominal e coxa.
- Amostra original feminina: 249 mulheres de 18 a 55 anos; validação cruzada em outra amostra de 82 mulheres.
- Os autores recomendam cautela especial na aplicação em mulheres acima de 40 anos.
- A fórmula de sete dobras feminina usa coeficiente de idade 0,00012828.

### Durnin & Womersley (1974)

- Quatro dobras: bíceps, tríceps, subescapular e supra-ilíaca.
- Usa logaritmo decimal da soma e coeficientes dependentes de sexo e faixa etária.
- A implementação deve manter a tabela etária explícita e rejeitar extrapolações.

### Siri (1961)

- Conversão da densidade corporal estimada para percentual de gordura: %G = 495 / D - 450.
- O resultado herda as limitações da densidade estimada e das premissas do modelo de dois compartimentos.

## Equações brasileiras em avaliação — ainda não implementadas

### Guedes (1985)

O artigo original disponível na Kinesis descreve 206 universitários (110 homens e 96 mulheres), com idades de 17 a 27 anos, e investiga diferenças de distribuição e espessura das dobras entre a amostra estudada e outras populações. O resumo disponível não fornece os coeficientes completos de uma equação preditiva. Portanto, não é suficiente, isoladamente, para implementar uma fórmula no software.

### Petroski / Pires Neto

O estudo de validação disponível avaliou 41 equações em 304 homens brasileiros, média de idade 30,17 ± 9,78 anos, usando pesagem hidrostática como critério. O resumo relata validade concorrente para equações generalizadas de Jackson & Pollock e cinco equações específicas de Guedes, mas não lista no resumo os coeficientes e locais anatômicos dessas cinco equações. É necessário consultar o texto integral/tabelas originais antes de codificar qualquer equação específica.

## Fontes primárias e validação

1. Jackson AS, Pollock ML. Generalized equations for predicting body density of men. British Journal of Nutrition. 1978;40(3):497–504.
2. Jackson AS, Pollock ML, Ward A. Generalized equations for predicting body density of women. Medicine & Science in Sports & Exercise. 1980;12(3):175–181. PMID: 7402053.
3. Durnin JVGA, Womersley J. Body fat assessed from total body density and its estimation from skinfold thickness. British Journal of Nutrition. 1974;32(1):77–97.
4. Siri WE. Body composition from fluid spaces and density. 1961.
5. Guedes DP. Estudo da gordura corporal através da mensuração dos valores de densidade corporal e da espessura de dobras cutâneas em universitários. Kinesis. 1985;1(2). DOI: 10.5902/231654648617.
6. Petroski EL, Pires Neto CS. Validação de equações antropométricas para a estimativa da densidade corporal em homens. Revista Brasileira de Atividade Física & Saúde. 1996;1(3):5–14. DOI: 10.12820/rbafs.v.1n3p5-14.

## Critérios antes de liberar novas equações

- Conferir fórmula, coeficientes, sítios anatômicos, ordem/unidade e faixa etária no texto primário.
- Implementar testes de regressão com casos calculados independentemente.
- Registrar população, critério de referência, erro padrão e limites de generalização quando informados.
- Não inferir validade em mulheres, atletas, idosos ou adolescentes a partir de estudos conduzidos em homens adultos.
