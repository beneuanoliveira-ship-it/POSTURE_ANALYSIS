# POSTURE ANALYSIS

Avaliação postural digital baseada em fotogrametria.

Este repositório contém uma versão web experimental do sistema, estruturada em torno do Protocolo de Portland. A classificação 5/3/1 deve ser calibrada e validada contra avaliadores humanos antes de qualquer uso científico ou clínico automatizado.

## Publicação
O workflow em `.github/workflows/deploy.yml` publica o site no GitHub Pages a cada push na branch `main`.

## Escopo
Protótipo experimental. Não é ferramenta diagnóstica nem substitui avaliação profissional.

## Beta 0.1

A beta demonstrativa está em preparação para publicação no GitHub Pages. Ela permite testar cadastros e registros com dados fictícios armazenados somente no navegador. Não possui autenticação, banco de dados remoto, sincronização ou compartilhamento entre instituições.

Consulte [BETA.md](BETA.md) antes de testar. A arquitetura proposta para autenticação, banco de dados, permissões e migração está em [docs/backend-architecture.md](docs/backend-architecture.md); ela ainda não representa uma integração ativa. **Não insira dados pessoais ou de saúde reais.** A beta não está liberada para uso operacional ou diagnóstico.
