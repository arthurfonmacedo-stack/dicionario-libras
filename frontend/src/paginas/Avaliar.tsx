import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import { Aviso, Campo, Carregando, formatarData, PlayerSinal, rotuloRegiao, SeloStatus, SemVideo, Titulo, usePagina } from "../componentes";
import { useApp } from "../contexto";
import type { Decisao, Proposta, Verbete } from "../tipos";
import { nomeProposta } from "./MinhasPropostas";
import { LinhaDoTempo } from "./PropostaDetalhe";

const OPCOES: { valor: Decisao; rotulo: string; dica: string }[] = [
  { valor: "APROVAR", rotulo: "Aprovar", dica: "O sinal é publicado no dicionário." },
  { valor: "PEDIR_AJUSTES", rotulo: "Pedir ajustes", dica: "O colaborador corrige e reenvia." },
  { valor: "REJEITAR", rotulo: "Rejeitar", dica: "A proposta é encerrada e o vídeo apagado em até 30 dias." },
];

export default function Avaliar() {
  const { id } = useParams();
  const navegar = useNavigate();
  const { usuario } = useApp();
  const [proposta, setProposta] = useState<Proposta | null>(null);
  const [existente, setExistente] = useState<Verbete | null>(null);
  const [decisao, setDecisao] = useState<Decisao | null>(null);
  const [comentario, setComentario] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  usePagina(proposta ? `Avaliar ${nomeProposta(proposta)}` : "Avaliar proposta");

  useEffect(() => {
    api
      .proposta(Number(id))
      .then((p) => {
        setProposta(p);
        if (p.verbete_existente) api.verbete(p.verbete_existente.id).then(setExistente).catch(() => undefined);
      })
      .catch((e: Error) => setErro(e.message));
  }, [id]);

  const avaliar = async (e: FormEvent) => {
    e.preventDefault();
    setErro("");
    if (!decisao) {
      setErro("Escolha uma decisão.");
      return;
    }
    if (decisao !== "APROVAR" && !comentario.trim()) {
      setErro("Escreva a justificativa: ela é obrigatória para rejeitar ou pedir ajustes.");
      return;
    }
    setEnviando(true);
    try {
      const p = await api.avaliar(proposta!.id, decisao, comentario);
      if (p.status === "APROVADA" && p.sinal_publicado_verbete_id) navegar(`/verbetes/${p.sinal_publicado_verbete_id}`);
      else navegar("/curadoria");
    } catch (err) {
      setErro((err as Error).message);
      setEnviando(false);
    }
  };

  if (!proposta) return erro ? <Aviso tipo="erro">{erro}</Aviso> : <Carregando />;
  const podeAvaliar = proposta.status === "PENDENTE" && proposta.autor_id !== usuario?.id;
  const c = proposta.consentimento;

  return (
    <div className="cartao">
      <p className="migalha"><Link to="/curadoria">← Fila de curadoria</Link></p>
      <div className="cabecalho-secao">
        <Titulo>Avaliar: {nomeProposta(proposta)}</Titulo>
        <SeloStatus status={proposta.status} />
      </div>
      <p className="dica">
        Enviada por {proposta.autor ?? "autor removido"}
        {proposta.enviado_em && ` em ${formatarData(proposta.enviado_em)}`}.
      </p>

      <div className="revisao">
        <div>
          {proposta.video?.url ? <PlayerSinal url={proposta.video.url} rotulo="Vídeo da proposta" /> : <SemVideo texto="Vídeo indisponível." />}
          {c && (
            <div className={`destaque ${c.maior_de_idade ? "" : "destaque-alerta"}`}>
              <p className="destaque-rotulo">Consentimento de uso de imagem</p>
              <p>
                Pessoa filmada: <strong>{c.nome_titular}</strong> ({c.maior_de_idade ? "maior de idade" : "menor de idade"})
                {!c.maior_de_idade && <> · responsável legal: <strong>{c.nome_responsavel}</strong></>}
              </p>
              <p className="dica">Termo v{c.versao_termo}, aceito em {formatarData(c.data_aceite)}.</p>
            </div>
          )}
        </div>
        <dl className="ficha">
          {proposta.tipo === "NOVO_VERBETE" ? (
            <>
              <div><dt>Palavra</dt><dd>{proposta.palavra?.toUpperCase()}</dd></div>
              <div><dt>Classe gramatical</dt><dd>{proposta.classe_gramatical?.nome ?? "—"}</dd></div>
              <div className="ficha-larga"><dt>Acepção</dt><dd>{proposta.acepcao}</dd></div>
              <div><dt>Assunto</dt><dd>{proposta.assunto?.nome ?? "—"}</dd></div>
            </>
          ) : (
            <div className="ficha-larga">
              <dt>Variação de</dt>
              <dd>
                <Link to={`/verbetes/${proposta.verbete_existente?.id}`} target="_blank">
                  {proposta.verbete_existente?.palavra}
                </Link>{" "}
                — {proposta.verbete_existente?.acepcao}
              </dd>
            </div>
          )}
          <div><dt>Região</dt><dd>{proposta.regiao?.nome}</dd></div>
          <div><dt>Configuração de mão</dt><dd>{proposta.configuracao_mao ? `${proposta.configuracao_mao.codigo} — ${proposta.configuracao_mao.descricao}` : "—"}</dd></div>
          <div className="ficha-larga"><dt>Como fazer o sinal</dt><dd>{proposta.descricao}</dd></div>
          <div><dt>Exemplo</dt><dd>{proposta.exemplo ?? "—"}</dd></div>
          <div><dt>Exemplo em Libras</dt><dd className="glosa">{proposta.exemplo_libras ?? "—"}</dd></div>
          {proposta.imagem && (
            <div className="ficha-larga">
              <dt>Imagem</dt>
              <dd><img src={proposta.imagem} alt={proposta.imagem_alt ?? ""} className="miniatura" /></dd>
            </div>
          )}
        </dl>
      </div>

      {existente && (
        <details className="comparacao">
          <summary>Sinais já publicados para {existente.palavra} ({existente.sinais.length})</summary>
          <ul className="lista-simples">
            {existente.sinais.map((s) => (
              <li key={s.id}>
                <span>
                  <strong>{rotuloRegiao(s)}</strong>
                  {s.padrao && " (padrão)"} — {s.configuracao_mao?.codigo}: {s.descricao}
                </span>
              </li>
            ))}
          </ul>
        </details>
      )}

      <LinhaDoTempo proposta={proposta} />

      {podeAvaliar ? (
        <form onSubmit={avaliar} className="form-decisao" noValidate>
          <h2>Sua decisão</h2>
          {erro && <Aviso tipo="erro">{erro}</Aviso>}
          <fieldset className="decisoes">
            <legend className="visualmente-oculto">Decisão</legend>
            {OPCOES.map((o) => (
              <label key={o.valor} className={`opcao-decisao opcao-${o.valor.toLowerCase()} ${decisao === o.valor ? "marcada" : ""}`}>
                <input type="radio" name="decisao" value={o.valor} checked={decisao === o.valor} onChange={() => setDecisao(o.valor)} />
                <span className="opcao-rotulo">{o.rotulo}</span>
                <span className="dica">{o.dica}</span>
              </label>
            ))}
          </fieldset>
          <Campo
            rotulo={decisao === "APROVAR" || !decisao ? "Comentário" : "Justificativa"}
            obrigatorio={decisao === "PEDIR_AJUSTES" || decisao === "REJEITAR"}
            dica={decisao === "PEDIR_AJUSTES" ? "Diga ao colaborador exatamente o que corrigir." : undefined}
          >
            {(p) => <textarea {...p} rows={4} value={comentario} onChange={(e) => setComentario(e.target.value)} />}
          </Campo>
          <div className="barra-acoes">
            <span />
            <button className="botao botao-primario" disabled={enviando || !decisao}>
              {enviando ? "Registrando…" : "Registrar decisão"}
            </button>
          </div>
        </form>
      ) : (
        proposta.status === "PENDENTE" && <Aviso tipo="info">Esta proposta é sua: outro curador precisa avaliá-la.</Aviso>
      )}
    </div>
  );
}
