# Revisão do relatório — Expansão do Dicionário de Libras

Revisão do `Relatorio_Final_AMS_Dicionario_Libras.pdf` (versão de 24/11/2026), cruzada com o site de referência
https://dicionario.ines.gov.br/ (consultado em 28/11/2026).

## O que o site do INES mostra de fato

- Cada verbete exibe: Assuntos, Palavras, Mão (imagem da configuração), Vídeo, Acepção, Exemplo, Exemplo Libras,
  Imagem, Classe Gramatical e **Origem**.
- **Origem é a região** (ex.: "Nacional"). Não é etimologia.
- Variantes e homônimos aparecem como palavras numeradas: `ABÓBORA1`/`ABÓBORA2` têm a **mesma acepção**, ambas com
  origem "Nacional", mas mão, vídeo, exemplo e exemplo em Libras diferentes. `ABRIR1..ABRIR5` são acepções diferentes.
- **Imagem** ilustra o significado (foto da abóbora), não o sinal.
- **Assunto** pode ser "NENHUM", então é opcional.

## Problemas de modelagem (diagrama de classes)

1. **Variação não é só regional.** ABÓBORA1/2 são duas variantes nacionais. Com `Sinal.uf` obrigatório e um único
   `padrao`, o modelo não representa esse caso. Sugestão: `regiao` (UF ou "Nacional") anulável/enum e permitir várias
   variantes na mesma região.
2. **`Verbete.origem` duplica `Sinal.uf`.** No INES, origem é região. Remover `origem` do Verbete ou deixar claro
   que se trata de outra coisa.
3. **Homônimos x variações (extensão 3a).** "A palavra já existe → oferecer como variação" está errado para
   homônimos (BANCO de sentar x BANCO financeiro). A chave do verbete é **palavra + acepção**. A extensão deve
   comparar a acepção ou deixar o colaborador escolher entre "novo sentido" e "variação de um verbete X".
4. **Campos em lugares diferentes do INES.** `exemplo` está em Verbete, mas no INES muda de uma variante para outra
   (ABÓBORA1 e 2 têm exemplos diferentes). `imagem` está em Sinal, mas no INES ilustra o significado (Verbete).
5. **Proposta não tem todos os campos.** Faltam `exemploLibras`, `imagem` e `descricao` (ver item 9). RF03 fala em
   "todos os campos", mas o colaborador não consegue propor todos.
6. **Listas auxiliares como String.** `assunto`, `classeGramatical`, `configuracaoMao` e `uf` são String, mas RF13
   diz que o administrador mantém essas listas. Deveriam ser classes (Assunto, ClasseGramatical,
   ConfiguracaoMao com imagem e texto alternativo, Regiao) associadas. Isso também atende o WCAG 1.1.1.
7. **`status` e `tipo` como String.** Deveriam ser enumerações (`StatusProposta`, `TipoProposta`), batendo com o
   Quadro 6.
8. **Um único `comentarioCurador`.** Perde o histórico quando há vários ciclos de ajuste, e a justificativa de
   rejeição não tem atributo próprio. Sugestão: classe `Avaliacao` (curador, decisão, comentário, data), 1 Proposta
   → * Avaliações.
9. **WCAG 1.2.1 sem suporte no modelo.** O Quadro 4 diz que o vídeo vem com "descrição textual", mas nenhuma classe
   tem esse atributo. Adicionar `descricao` em Sinal.
10. **Multiplicidades que contradizem a LGPD.** "Conta excluída: contribuições aprovadas ficam sem o nome do autor"
    exige `Proposta.autor` e `RegistroHistorico.autor` **0..1**, não 1. "Proposta rejeitada: vídeo apagado em 30 dias"
    exige `Proposta → Video` **0..1**, não 1.
11. **Pedido de remoção (RF12) sem classe nem ator.** Não existe `SolicitacaoRemocao` e não está definido quem
    atende o pedido (curador? administrador?). Sem verificação, qualquer pessoa derruba qualquer vídeo pelo
    formulário público. É preciso definir uma fila de análise e o prazo (RNF08).
12. **Sinal de verbete novo.** Na Figura 3, `adicionarSinal` é chamado em um `:Verbete` que já existe. Para uma
    palavra nova, falta criar o Verbete na aprovação.
13. **Excluir o último Sinal.** Verbete tem `1..*` sinais. Falta dizer o que acontece ao excluir o último (o
    verbete também é excluído? exclusão lógica para manter o histórico do RF09?).

## Problemas nos fluxos (sequência e atividades)

14. **Estado entre chamadas.** Na Figura 2, `iniciarProposta(dados)`, `aceitarTermo` e `enviarVideo` são três
    chamadas, mas a Proposta só nasce no fim. Numa API REST, o servidor teria de guardar esse estado em algum lugar.
    Duas opções: (a) estado `RASCUNHO` criado em `iniciarProposta`; (b) um único envio multipart com dados, termo e
    vídeo. A opção (a) muda o Quadro 6.
15. **Consentimento órfão.** O Consentimento é criado antes de o vídeo ser validado. Se o vídeo for inválido e o
    colaborador desistir, o Consentimento fica sem Vídeo.
16. **`converterParaMP4()` nunca é chamado** nos diagramas de sequência, embora o RNF06 exija a conversão. A
    conversão costuma ser assíncrona (fila/worker), o que afeta a arquitetura.
17. **Correção após ajustes pula validações.** Nas Figuras 5 e na extensão 11a, o colaborador corrige e volta ao
    passo 8 ("Pendente"). Se ele trocar o vídeo, a validação (7) e o consentimento (4–5) da nova pessoa filmada não
    são refeitos.
18. **Atividade x caso de uso, extensão 3a.** O caso de uso diz que o sistema *oferece* cadastrar como variação. A
    Figura 4 mostra o sistema tratando como variação automaticamente, sem escolha do colaborador.
19. **Estados que faltam no Quadro 6.** Não há como o colaborador desistir de uma proposta em
    `AJUSTES_SOLICITADOS` (ela fica parada para sempre). Também não está previsto o caso de o consentimento ser
    revogado enquanto a proposta está `PENDENTE`.

## Requisitos

20. **RF04 x histórias.** RF04 lista Colaborador como ator de "indicação de sinal padrão", mas a história diz que só
    o curador marca o padrão.
21. **Falta um RF de cadastro.** O caso de uso exige colaborador autenticado e o RF10 só autentica. Ninguém cria a
    conta do colaborador (autocadastro? convite?).
22. **Curador aprovando a própria proposta.** Se um curador também propõe sinais, deveria haver uma regra que o
    impeça de aprovar a própria proposta.
23. **`Usuario.papel: String` único.** O RF18 fala em atribuir e remover papéis (no plural). Falta definir se um
    usuário pode ter mais de um papel.
24. **RNF06.** Falta dizer quais formatos de entrada são aceitos (MP4, WebM, MOV?) e uma duração máxima.
25. **WCAG.** O texto diz "o sistema mira o nível AA", mas o Quadro 4 lista só parte dos critérios AA (faltam, por
    exemplo, 1.3.1, 1.4.10 Refluxo, 1.4.11, 2.4.2, 2.4.3 e 3.1.1). Vale escrever "principais critérios
    considerados". A nota do Lighthouse e o axe também não garantem conformidade sozinhos.
26. **Referências.** A Lei 8.069 (ECA) aparece nas referências mas não é citada no texto. A URL do INES nas
    referências (`ines.gov.br/dicionario-de-libras/`) é diferente da do dicionário (`dicionario.ines.gov.br`).
27. **Seções 4 e 5 pendentes.** Faltam o padrão arquitetural e o repositório, que saem da implementação.
