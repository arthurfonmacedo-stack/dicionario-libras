import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, type FiltrosBusca } from "../api";
import { Aviso, Carregando, usePagina } from "../componentes";
import { useApp } from "../contexto";
import type { VerbeteResumo } from "../tipos";

const LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");
const POR_PAGINA = 24;

function lerFiltros(p: URLSearchParams): FiltrosBusca {
  const num = (k: string) => (p.get(k) ? Number(p.get(k)) : undefined);
  return {
    q: p.get("q") ?? undefined,
    campo: (p.get("campo") as FiltrosBusca["campo"]) ?? undefined,
    letra: p.get("letra") ?? undefined,
    assunto_id: num("assunto_id"),
    configuracao_mao_id: num("configuracao_mao_id"),
    regiao_id: num("regiao_id"),
  };
}

export default function Busca() {
  usePagina("Buscar sinais");
  const { catalogo } = useApp();
  const [params, setParams] = useSearchParams();
  const filtros = lerFiltros(params);
  const chave = params.toString();

  const [texto, setTexto] = useState(filtros.q ?? "");
  const [itens, setItens] = useState<VerbeteResumo[]>([]);
  const [total, setTotal] = useState(0);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState("");

  useEffect(() => {
    setTexto(filtros.q ?? "");
    setCarregando(true);
    setErro("");
    api
      .buscar({ ...filtros, limite: POR_PAGINA })
      .then((r) => {
        setItens(r.itens);
        setTotal(r.total);
      })
      .catch((e: Error) => setErro(e.message))
      .finally(() => setCarregando(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chave]);

  const mudar = (novos: Partial<Record<keyof FiltrosBusca, string | number | undefined>>) => {
    const p = new URLSearchParams(params);
    for (const [k, v] of Object.entries(novos)) {
      if (v === undefined || v === "") p.delete(k);
      else p.set(k, String(v));
    }
    setParams(p);
  };

  const pesquisar = (e: FormEvent) => {
    e.preventDefault();
    mudar({ q: texto.trim() || undefined, letra: undefined });
  };

  const maisResultados = async () => {
    const r = await api.buscar({ ...filtros, limite: POR_PAGINA, deslocamento: itens.length });
    setItens((atual) => [...atual, ...r.itens]);
  };

  const temFiltro = Object.values(filtros).some((v) => v !== undefined);

  return (
    <>
      <section className="heroi">
        <h1>Encontre um sinal em Libras</h1>
        <p className="heroi-sub">Pesquise pela palavra em português e veja o vídeo de cada variação regional.</p>
        <form className="busca" role="search" onSubmit={pesquisar}>
          <label htmlFor="termo" className="visualmente-oculto">
            Termo de busca
          </label>
          <input
            id="termo"
            type="search"
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            placeholder="Ex.: pai, escola, abóbora…"
            autoComplete="off"
          />
          <label htmlFor="campo" className="visualmente-oculto">
            Buscar em
          </label>
          <select id="campo" value={filtros.campo ?? "palavra"} onChange={(e) => mudar({ campo: e.target.value === "palavra" ? undefined : e.target.value })}>
            <option value="palavra">na palavra</option>
            <option value="acepcao">no significado</option>
            <option value="exemplo">nos exemplos</option>
          </select>
          <button type="submit" className="botao botao-primario">
            Buscar
          </button>
        </form>
      </section>

      <nav aria-label="Navegar por letra" className="letras">
        <ul>
          {LETRAS.map((l) => (
            <li key={l}>
              <button
                type="button"
                aria-pressed={filtros.letra === l}
                onClick={() => mudar({ letra: filtros.letra === l ? undefined : l, q: undefined })}
              >
                {l}
              </button>
            </li>
          ))}
        </ul>
      </nav>

      <div className="layout-busca">
        <aside className="filtros" aria-labelledby="titulo-filtros">
          <h2 id="titulo-filtros">Filtros</h2>
          <div className="campo">
            <label htmlFor="f-assunto">Assunto</label>
            <select id="f-assunto" value={filtros.assunto_id ?? ""} onChange={(e) => mudar({ assunto_id: e.target.value })}>
              <option value="">Todos</option>
              {catalogo?.assuntos.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.nome}
                </option>
              ))}
            </select>
          </div>
          <div className="campo">
            <label htmlFor="f-mao">Configuração de mão</label>
            <select id="f-mao" value={filtros.configuracao_mao_id ?? ""} onChange={(e) => mudar({ configuracao_mao_id: e.target.value })}>
              <option value="">Todas</option>
              {catalogo?.configuracoes_mao.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.codigo} — {m.descricao}
                </option>
              ))}
            </select>
          </div>
          <div className="campo">
            <label htmlFor="f-regiao">Região</label>
            <select id="f-regiao" value={filtros.regiao_id ?? ""} onChange={(e) => mudar({ regiao_id: e.target.value })}>
              <option value="">Todas</option>
              {catalogo?.regioes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.nome}
                </option>
              ))}
            </select>
          </div>
          {temFiltro && (
            <button type="button" className="botao botao-fantasma" onClick={() => setParams(new URLSearchParams())}>
              Limpar filtros
            </button>
          )}
        </aside>

        <section className="resultados" aria-labelledby="titulo-resultados">
          <h2 id="titulo-resultados" className="resultados-titulo" aria-live="polite">
            {carregando ? "Buscando…" : `${total} ${total === 1 ? "verbete encontrado" : "verbetes encontrados"}`}
          </h2>
          {erro && <Aviso tipo="erro">{erro}</Aviso>}
          {carregando ? (
            <Carregando />
          ) : itens.length === 0 && !erro ? (
            <div className="vazio">
              <p>Nenhum verbete encontrado.</p>
              <p>
                Conhece este sinal? <Link to="/propor">Proponha para o dicionário</Link>.
              </p>
            </div>
          ) : (
            <ul className="grade-verbetes">
              {itens.map((v) => (
                <li key={v.id}>
                  <Link to={`/verbetes/${v.id}`} className="cartao-verbete">
                    <span className="cartao-palavra">{v.palavra}</span>
                    <span className="cartao-acepcao">{v.acepcao}</span>
                    <span className="cartao-meta">
                      {v.classe_gramatical && <span>{v.classe_gramatical}</span>}
                      {v.assunto && <span>{v.assunto}</span>}
                    </span>
                    <span className="chips" aria-label={`Regiões: ${v.regioes.join(", ")}`}>
                      {v.regioes.map((r) => (
                        <span key={r} className="chip">
                          {r === "NAC" ? "Nacional" : r}
                        </span>
                      ))}
                      {v.total_sinais > 1 && <span className="chip chip-destaque">{v.total_sinais} variações</span>}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
          {!carregando && itens.length < total && (
            <button type="button" className="botao botao-bloco" onClick={maisResultados}>
              Mostrar mais ({total - itens.length} restantes)
            </button>
          )}
        </section>
      </div>
    </>
  );
}
