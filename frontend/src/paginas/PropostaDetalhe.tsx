import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { api } from "../api";
import { Aviso, Carregando, formatarData, PlayerSinal, SeloStatus, SemVideo, Titulo, usePagina } from "../componentes";
import { EDITAVEIS, ROTULO_DECISAO, type Proposta } from "../tipos";
import { nomeProposta } from "./MinhasPropostas";

export function LinhaDoTempo({ proposta }: { proposta: Proposta }) {
  if (proposta.avaliacoes.length === 0) return null;
  return (
    <section aria-labelledby="t-avaliacoes">
      <h2 id="t-avaliacoes">Avaliações</h2>
      <ol className="linha-tempo">
        {proposta.avaliacoes.map((a) => (
          <li key={a.id} className={`decisao-${a.decisao.toLowerCase()}`}>
            <p>
              <strong>{ROTULO_DECISAO[a.decisao]}</strong> por {a.curador ?? "curador removido"} em {formatarData(a.data)}
            </p>
            {a.comentario && <blockquote>{a.comentario}</blockquote>}
          </li>
        ))}
      </ol>
    </section>
  );
}

export default function PropostaDetalhe() {
  const { id } = useParams();
  const local = useLocation();
  const [proposta, setProposta] = useState<Proposta | null>(null);
  const [erro, setErro] = useState("");
  usePagina(proposta ? `Proposta ${nomeProposta(proposta)}` : "Proposta");

  useEffect(() => {
    api.proposta(Number(id)).then(setProposta).catch((e: Error) => setErro(e.message));
  }, [id]);

  const cancelar = async () => {
    if (!proposta || !window.confirm("Cancelar esta proposta? O vídeo enviado será apagado.")) return;
    try {
      setProposta(await api.cancelarProposta(proposta.id));
    } catch (e) {
      setErro((e as Error).message);
    }
  };

  if (erro) return <Aviso tipo="erro">{erro}</Aviso>;
  if (!proposta) return <Carregando />;
  const enviada = (local.state as { enviada?: boolean } | null)?.enviada;

  return (
    <div className="cartao">
      <p className="migalha"><Link to="/minhas-propostas">← Minhas propostas</Link></p>
      <div className="cabecalho-secao">
        <Titulo>{nomeProposta(proposta)}</Titulo>
        <SeloStatus status={proposta.status} />
      </div>
      {enviada && proposta.status === "PENDENTE" && (
        <Aviso tipo="sucesso">Proposta enviada. Os curadores foram avisados e você receberá uma notificação quando ela for avaliada.</Aviso>
      )}
      {proposta.status === "APROVADA" && proposta.sinal_publicado_verbete_id && (
        <Aviso tipo="sucesso">
          Seu sinal foi publicado. <Link to={`/verbetes/${proposta.sinal_publicado_verbete_id}`}>Ver no dicionário</Link>.
        </Aviso>
      )}
      {proposta.status === "REJEITADA" && (
        <Aviso tipo="info">O vídeo desta proposta será apagado em até 30 dias, conforme a política de descarte.</Aviso>
      )}

      <div className="revisao">
        <div>
          {proposta.video?.url ? <PlayerSinal url={proposta.video.url} rotulo="Vídeo da proposta" /> : <SemVideo texto="Sem vídeo disponível." />}
        </div>
        <dl className="ficha">
          {proposta.tipo === "NOVO_VERBETE" && (
            <div className="ficha-larga"><dt>Acepção</dt><dd>{proposta.acepcao ?? "—"}</dd></div>
          )}
          <div><dt>Região</dt><dd>{proposta.regiao?.nome ?? "—"}</dd></div>
          <div><dt>Configuração de mão</dt><dd>{proposta.configuracao_mao?.codigo ?? "—"}</dd></div>
          <div className="ficha-larga"><dt>Como fazer o sinal</dt><dd>{proposta.descricao ?? "—"}</dd></div>
          <div><dt>Criada em</dt><dd>{formatarData(proposta.criado_em)}</dd></div>
          {proposta.enviado_em && <div><dt>Enviada em</dt><dd>{formatarData(proposta.enviado_em)}</dd></div>}
        </dl>
      </div>

      <LinhaDoTempo proposta={proposta} />

      {EDITAVEIS.includes(proposta.status) && (
        <div className="barra-acoes">
          <button type="button" className="botao botao-perigo" onClick={cancelar}>Cancelar proposta</button>
          <Link to={`/propostas/${proposta.id}/editar`} className="botao botao-primario">
            {proposta.status === "AJUSTES_SOLICITADOS" ? "Corrigir e reenviar" : "Continuar preenchendo"}
          </Link>
        </div>
      )}
    </div>
  );
}
