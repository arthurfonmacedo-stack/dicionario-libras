import { useEffect, useState, type KeyboardEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { Aviso, Carregando, PlayerSinal, rotuloRegiao, SemVideo, Titulo, usePagina } from "../componentes";
import { useApp } from "../contexto";
import type { Verbete } from "../tipos";

export default function VerbetePagina() {
  const { id } = useParams();
  const { usuario, tem } = useApp();
  const [verbete, setVerbete] = useState<Verbete | null>(null);
  const [erro, setErro] = useState("");
  const [ativo, setAtivo] = useState(0);
  usePagina(verbete?.palavra ?? "Verbete");

  useEffect(() => {
    setVerbete(null);
    setAtivo(0);
    api
      .verbete(Number(id))
      .then(setVerbete)
      .catch((e: Error) => setErro(e.message));
  }, [id]);

  if (erro) return <Aviso tipo="erro">{erro}</Aviso>;
  if (!verbete) return <Carregando />;

  const sinal = verbete.sinais[ativo];
  const multiplos = verbete.sinais.length > 1;

  // Abas acessíveis: setas navegam entre as variações (padrão WAI-ARIA).
  const teclas = (e: KeyboardEvent) => {
    const n = verbete.sinais.length;
    let novo = ativo;
    if (e.key === "ArrowRight") novo = (ativo + 1) % n;
    else if (e.key === "ArrowLeft") novo = (ativo - 1 + n) % n;
    else if (e.key === "Home") novo = 0;
    else if (e.key === "End") novo = n - 1;
    else return;
    e.preventDefault();
    setAtivo(novo);
    document.getElementById(`aba-${verbete.sinais[novo].id}`)?.focus();
  };

  return (
    <article className="verbete">
      <p className="migalha">
        <Link to="/">← Voltar para a busca</Link>
      </p>
      <header className="verbete-cabecalho">
        <div>
          <Titulo>{verbete.palavra}</Titulo>
          <p className="verbete-meta">
            {verbete.classe_gramatical && <span>{verbete.classe_gramatical.nome}</span>}
            {verbete.assunto && (
              <Link to={`/?assunto_id=${verbete.assunto.id}`} className="chip">
                {verbete.assunto.nome}
              </Link>
            )}
          </p>
        </div>
        <div className="acoes">
          {usuario && tem("COLABORADOR") && (
            <Link to={`/propor?variacao=${verbete.id}`} className="botao">
              Propor variação
            </Link>
          )}
          {tem("CURADOR") && (
            <Link to={`/verbetes/${verbete.id}/editar`} className="botao botao-primario">
              Editar verbete
            </Link>
          )}
        </div>
      </header>

      <div className="verbete-corpo">
        <section className="verbete-significado" aria-labelledby="t-acepcao">
          <h2 id="t-acepcao">Significado</h2>
          <p className="acepcao">{verbete.acepcao}</p>
          {verbete.imagem && <img className="verbete-imagem" src={verbete.imagem} alt={verbete.imagem_alt ?? ""} />}
        </section>

        <section className="verbete-sinais" aria-labelledby="t-sinais">
          <h2 id="t-sinais">{multiplos ? `Sinais (${verbete.sinais.length} variações)` : "Sinal"}</h2>
          {multiplos && (
            <div role="tablist" aria-label="Variações do sinal" className="abas" onKeyDown={teclas}>
              {verbete.sinais.map((s, i) => (
                <button
                  key={s.id}
                  id={`aba-${s.id}`}
                  role="tab"
                  type="button"
                  aria-selected={i === ativo}
                  aria-controls={`painel-${s.id}`}
                  tabIndex={i === ativo ? 0 : -1}
                  onClick={() => setAtivo(i)}
                >
                  {rotuloRegiao(s)}
                  {s.padrao && <span className="aba-padrao">padrão</span>}
                </button>
              ))}
            </div>
          )}
          <div
            id={`painel-${sinal.id}`}
            role={multiplos ? "tabpanel" : undefined}
            aria-labelledby={multiplos ? `aba-${sinal.id}` : undefined}
            className="painel-sinal"
          >
            {sinal.video?.url ? (
              <PlayerSinal key={sinal.id} url={sinal.video.url} rotulo={`Vídeo do sinal ${verbete.palavra}, ${rotuloRegiao(sinal)}`} />
            ) : (
              <SemVideo />
            )}
            <dl className="ficha">
              <div>
                <dt>Região</dt>
                <dd>
                  {sinal.regiao.nome}
                  {sinal.padrao && " · sinal padrão"}
                </dd>
              </div>
              {sinal.configuracao_mao && (
                <div>
                  <dt>Configuração de mão</dt>
                  <dd>
                    {sinal.configuracao_mao.imagem && (
                      <img src={sinal.configuracao_mao.imagem} alt={sinal.configuracao_mao.descricao} className="mao-img" />
                    )}
                    <strong>{sinal.configuracao_mao.codigo}</strong> — {sinal.configuracao_mao.descricao}
                  </dd>
                </div>
              )}
              {sinal.descricao && (
                <div className="ficha-larga">
                  <dt>Como fazer o sinal</dt>
                  <dd>{sinal.descricao}</dd>
                </div>
              )}
              {sinal.exemplo && (
                <div>
                  <dt>Exemplo</dt>
                  <dd>{sinal.exemplo}</dd>
                </div>
              )}
              {sinal.exemplo_libras && (
                <div>
                  <dt>Exemplo em Libras (glosa)</dt>
                  <dd className="glosa">{sinal.exemplo_libras}</dd>
                </div>
              )}
            </dl>
          </div>
        </section>
      </div>
    </article>
  );
}
