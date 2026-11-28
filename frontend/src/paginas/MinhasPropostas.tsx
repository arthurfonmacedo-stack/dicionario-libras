import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Aviso, Carregando, formatarData, SeloStatus, Titulo, usePagina } from "../componentes";
import type { Proposta } from "../tipos";

export function nomeProposta(p: Proposta): string {
  if (p.tipo === "VARIACAO") return `${p.verbete_existente?.palavra ?? "?"} (variação${p.regiao ? ` ${p.regiao.sigla === "NAC" ? "nacional" : p.regiao.sigla}` : ""})`;
  return p.palavra?.toUpperCase() || "(sem palavra)";
}

export default function MinhasPropostas() {
  usePagina("Minhas propostas");
  const [propostas, setPropostas] = useState<Proposta[] | null>(null);
  const [erro, setErro] = useState("");

  useEffect(() => {
    api.minhasPropostas().then(setPropostas).catch((e: Error) => setErro(e.message));
  }, []);

  return (
    <div className="cartao">
      <div className="cabecalho-secao">
        <Titulo>Minhas propostas</Titulo>
        <Link to="/propor" className="botao botao-primario">
          + Propor sinal
        </Link>
      </div>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {!propostas ? (
        <Carregando />
      ) : propostas.length === 0 ? (
        <p className="vazio">Você ainda não enviou nenhuma proposta.</p>
      ) : (
        <table className="tabela">
          <caption className="visualmente-oculto">Suas propostas e o status de cada uma</caption>
          <thead>
            <tr>
              <th scope="col">Proposta</th>
              <th scope="col">Status</th>
              <th scope="col">Atualizada em</th>
              <th scope="col"><span className="visualmente-oculto">Ações</span></th>
            </tr>
          </thead>
          <tbody>
            {propostas.map((p) => (
              <tr key={p.id}>
                <td>
                  <Link to={`/minhas-propostas/${p.id}`}>{nomeProposta(p)}</Link>
                  <span className="dica"> #{p.id}</span>
                </td>
                <td><SeloStatus status={p.status} /></td>
                <td>{formatarData(p.atualizado_em)}</td>
                <td className="celula-acoes">
                  {p.status === "AJUSTES_SOLICITADOS" && (
                    <Link to={`/propostas/${p.id}/editar`} className="botao botao-pequeno botao-primario">Corrigir</Link>
                  )}
                  {p.status === "RASCUNHO" && (
                    <Link to={`/propostas/${p.id}/editar`} className="botao botao-pequeno">Continuar</Link>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
