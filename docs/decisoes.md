# Decisões de implementação

Decididas em 28/11/2026.

## Stack
- **Backend:** Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL, ffmpeg para converter vídeo (MP4 até 720p).
- **Frontend:** React, Vite, TypeScript.
- **Infra:** docker-compose. Vídeos ficam em disco local. Notificações ficam dentro do app, e o "e-mail" só vai
  para o log.

## Escopo do protótipo
- Consulta: busca por palavra, letra, assunto e configuração de mão; página do verbete com as variações; player com
  pausa, repetição e velocidade.
- Fluxo modelado: proposta com termo, consentimento (com o caso de menor de idade) e vídeo; fila do curador;
  aprovar, pedir ajustes ou rejeitar; reenvio; notificações; histórico.
- Fora do escopo por enquanto: telas de administração de papéis e de listas auxiliares (os dados entram por seed) e
  o formulário público de remoção (RF12).

## Ajustes ao modelo do relatório (os diagramas precisam ser atualizados)
Os números se referem aos itens de `revisao-relatorio.md`.

- `Verbete(palavra, acepcao, imagem, classeGramatical, assunto?)`, único por palavra + acepção (itens 3 e 4).
- `Sinal(regiao, padrao, configuracaoMao, exemplo, exemploLibras, descricao, video?)`, com várias variantes por
  região permitidas (itens 1, 4 e 9).
- `Verbete.origem` deixa de existir, porque a região fica no Sinal (item 2).
- Listas auxiliares viram entidades: `Assunto`, `ClasseGramatical`, `ConfiguracaoMao(imagem, textoAlternativo)` e
  `Regiao` (UF ou Nacional) (item 6).
- Enums `StatusProposta` (RASCUNHO, PENDENTE, AJUSTES_SOLICITADOS, APROVADA, REJEITADA, CANCELADA) e
  `TipoProposta` (NOVO_VERBETE, VARIACAO) (itens 7, 14 e 19).
- `Avaliacao(curador, decisao, comentario, data)`: uma Proposta tem várias (item 8).
- Autor 0..1 em Proposta e em RegistroHistorico; Proposta → Video 0..1 (item 10).
- A aprovação cria o Verbete quando o tipo é NOVO_VERBETE (item 12).
- Exclusão lógica de Verbete e Sinal, para manter o histórico (item 13).
- Trocar o vídeo no reenvio exige validar o vídeo de novo e registrar um novo consentimento (item 17).
- Um curador não pode avaliar a própria proposta (item 22).
- `Usuario` pode ter vários papéis (item 23).
- Autocadastro do colaborador; curadores e administrador vêm do seed (item 21).
