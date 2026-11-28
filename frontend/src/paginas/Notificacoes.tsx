import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import { Aviso, Carregando, formatarData, Titulo, usePagina } from "../componentes";
import type { Notificacao } from "../tipos";

export default function Notificacoes() {
  usePagina("Notificações");
  const navegar = useNavigate();
  const [lista, setLista] = useState<Notificacao[] | null>(null);
  const [erro, setErro] = useState("");

  const carregar = () => api.notificacoes().then(setLista).catch((e: Error) => setErro(e.message));
  useEffect(() => {
    void carregar();
  }, []);

  const abrir = async (n: Notificacao) => {
    if (!n.lida) await api.marcarLida(n.id).catch(() => undefined);
    if (n.link) navegar(n.link);
    else void carregar();
  };

  const naoLidas = lista?.filter((n) => !n.lida).length ?? 0;

  return (
    <div className="cartao">
      <div className="cabecalho-secao">
        <Titulo>Notificações</Titulo>
        {naoLidas > 0 && (
          <button type="button" className="botao botao-fantasma" onClick={() => api.marcarTodasLidas().then(carregar)}>
            Marcar todas como lidas
          </button>
        )}
      </div>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {!lista ? (
        <Carregando />
      ) : lista.length === 0 ? (
        <p className="vazio">Nenhuma notificação por enquanto.</p>
      ) : (
        <ul className="lista-notificacoes">
          {lista.map((n) => (
            <li key={n.id} className={n.lida ? "" : "nao-lida"}>
              <button type="button" onClick={() => abrir(n)}>
                {!n.lida && <span className="visualmente-oculto">Não lida: </span>}
                <span className="notif-msg">{n.mensagem}</span>
                <span className="dica">{formatarData(n.criada_em)}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
