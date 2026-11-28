import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Aviso, Carregando, formatarData, Titulo, usePagina } from "../componentes";
import { useApp } from "../contexto";
import type { Proposta } from "../tipos";
import { nomeProposta } from "./MinhasPropostas";

export default function Curadoria() {
  usePagina("Curadoria");
  const { usuario } = useApp();
  const [fila, setFila] = useState<Proposta[] | null>(null);
  const [erro, setErro] = useState("");

  useEffect(() => {
    api.pendentes().then(setFila).catch((e: Error) => setErro(e.message));
  }, []);

  return (
    <div className="cartao">
      <Titulo>Fila de curadoria</Titulo>
      <p>Propostas aguardando avaliação, da mais antiga para a mais recente.</p>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {!fila ? (
        <Carregando />
      ) : fila.length === 0 ? (
        <p className="vazio">Nenhuma proposta pendente. 🎉</p>
      ) : (
        <ul className="lista-fila">
          {fila.map((p) => {
            const propria = p.autor_id === usuario?.id;
            return (
              <li key={p.id}>
                <div>
                  <p className="fila-titulo">
                    {propria ? nomeProposta(p) : <Link to={`/curadoria/${p.id}`}>{nomeProposta(p)}</Link>}
                    <span className="chip">{p.tipo === "VARIACAO" ? "Variação" : "Verbete novo"}</span>
                    {p.avaliacoes.length > 0 && <span className="chip chip-destaque">Reenviada</span>}
                  </p>
                  <p className="dica">
                    por {p.autor ?? "autor removido"} · enviada em {p.enviado_em ? formatarData(p.enviado_em) : "—"}
                  </p>
                </div>
                {propria ? (
                  <span className="dica">Sua proposta: outro curador avalia</span>
                ) : (
                  <Link to={`/curadoria/${p.id}`} className="botao botao-primario botao-pequeno">Avaliar</Link>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
