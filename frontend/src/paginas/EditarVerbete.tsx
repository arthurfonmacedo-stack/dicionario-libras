import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import { Aviso, Campo, Carregando, formatarData, rotuloRegiao, Titulo, usePagina } from "../componentes";
import { useApp } from "../contexto";
import type { Historico, Sinal, Verbete } from "../tipos";

function FormSinal({ sinal, aoMudar, setErro }: { sinal: Sinal; aoMudar: () => void; setErro: (m: string) => void }) {
  const { catalogo } = useApp();
  const [dados, setDados] = useState({
    regiao_id: sinal.regiao.id,
    configuracao_mao_id: sinal.configuracao_mao?.id ?? null,
    descricao: sinal.descricao ?? "",
    exemplo: sinal.exemplo ?? "",
    exemplo_libras: sinal.exemplo_libras ?? "",
  });
  const [salvo, setSalvo] = useState(false);

  const executar = async (acao: () => Promise<unknown>) => {
    setErro("");
    try {
      await acao();
      aoMudar();
    } catch (e) {
      setErro((e as Error).message);
    }
  };

  const salvar = (e: FormEvent) => {
    e.preventDefault();
    void executar(async () => {
      await api.editarSinal(sinal.id, dados);
      setSalvo(true);
      window.setTimeout(() => setSalvo(false), 2500);
    });
  };

  return (
    <form className="sinal-edicao" onSubmit={salvar}>
      <h3>
        Sinal {rotuloRegiao(sinal)} {sinal.padrao && <span className="chip chip-destaque">padrão</span>}
        {!sinal.video && <span className="chip">sem vídeo</span>}
      </h3>
      <div className="linha">
        <Campo rotulo="Região" obrigatorio>
          {(p) => (
            <select {...p} value={dados.regiao_id} onChange={(e) => setDados({ ...dados, regiao_id: Number(e.target.value) })}>
              {catalogo?.regioes.map((r) => <option key={r.id} value={r.id}>{r.nome}</option>)}
            </select>
          )}
        </Campo>
        <Campo rotulo="Configuração de mão">
          {(p) => (
            <select {...p} value={dados.configuracao_mao_id ?? ""} onChange={(e) => setDados({ ...dados, configuracao_mao_id: e.target.value ? Number(e.target.value) : null })}>
              <option value="">—</option>
              {catalogo?.configuracoes_mao.map((m) => <option key={m.id} value={m.id}>{m.codigo} — {m.descricao}</option>)}
            </select>
          )}
        </Campo>
      </div>
      <Campo rotulo="Como fazer o sinal">
        {(p) => <textarea {...p} rows={2} value={dados.descricao} onChange={(e) => setDados({ ...dados, descricao: e.target.value })} />}
      </Campo>
      <div className="linha">
        <Campo rotulo="Exemplo">
          {(p) => <input {...p} value={dados.exemplo} onChange={(e) => setDados({ ...dados, exemplo: e.target.value })} />}
        </Campo>
        <Campo rotulo="Exemplo em Libras">
          {(p) => <input {...p} value={dados.exemplo_libras} onChange={(e) => setDados({ ...dados, exemplo_libras: e.target.value })} />}
        </Campo>
      </div>
      <div className="barra-acoes">
        <span className="grupo-botoes">
          {!sinal.padrao && (
            <button type="button" className="botao" onClick={() => executar(() => api.definirPadrao(sinal.id))}>
              Marcar como padrão
            </button>
          )}
          <button
            type="button"
            className="botao botao-perigo"
            onClick={() => window.confirm(`Excluir o sinal ${rotuloRegiao(sinal)}?`) && executar(() => api.excluirSinal(sinal.id))}
          >
            Excluir sinal
          </button>
        </span>
        <span className="grupo-botoes">
          {salvo && <span role="status" className="ok">Salvo ✓</span>}
          <button className="botao botao-primario">Salvar sinal</button>
        </span>
      </div>
    </form>
  );
}

export default function EditarVerbete() {
  const { id } = useParams();
  const navegar = useNavigate();
  const { catalogo } = useApp();
  const [verbete, setVerbete] = useState<Verbete | null>(null);
  const [historico, setHistorico] = useState<Historico[]>([]);
  const [dados, setDados] = useState({ palavra: "", acepcao: "", classe_gramatical_id: null as number | null, assunto_id: null as number | null, imagem_alt: "" });
  const [erro, setErro] = useState("");
  const [aviso, setAviso] = useState("");
  usePagina(verbete ? `Editar ${verbete.palavra}` : "Editar verbete");

  const carregar = useCallback(async () => {
    try {
      const v = await api.verbete(Number(id));
      setVerbete(v);
      setDados({ palavra: v.palavra, acepcao: v.acepcao, classe_gramatical_id: v.classe_gramatical?.id ?? null, assunto_id: v.assunto?.id ?? null, imagem_alt: v.imagem_alt ?? "" });
      setHistorico(await api.historico(Number(id)));
    } catch (e) {
      // O verbete some quando o último sinal é excluído.
      setVerbete(null);
      setErro((e as Error).message);
    }
  }, [id]);

  useEffect(() => {
    void carregar();
  }, [carregar]);

  const salvar = async (e: FormEvent) => {
    e.preventDefault();
    setErro("");
    try {
      await api.editarVerbete(Number(id), dados);
      setAviso("Verbete salvo.");
      await carregar();
    } catch (err) {
      setErro((err as Error).message);
    }
  };

  const excluir = async () => {
    if (!window.confirm("Excluir este verbete e todos os seus sinais? Ele sai do dicionário, mas o histórico é mantido.")) return;
    try {
      await api.excluirVerbete(Number(id));
      navegar("/");
    } catch (err) {
      setErro((err as Error).message);
    }
  };

  const trocarImagem = async (f: File | undefined) => {
    if (!f) return;
    try {
      await api.trocarImagemVerbete(Number(id), f);
      await carregar();
    } catch (err) {
      setErro((err as Error).message);
    }
  };

  if (!verbete) return erro ? <Aviso tipo="erro">{erro} <Link to="/">Voltar para a busca</Link></Aviso> : <Carregando />;

  return (
    <div className="cartao">
      <p className="migalha"><Link to={`/verbetes/${verbete.id}`}>← Ver verbete</Link></p>
      <Titulo>Editar {verbete.palavra}</Titulo>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {aviso && <Aviso tipo="sucesso">{aviso}</Aviso>}

      <form onSubmit={salvar}>
        <fieldset>
          <legend>Verbete</legend>
          <div className="linha">
            <Campo rotulo="Palavra" obrigatorio>
              {(p) => <input {...p} value={dados.palavra} onChange={(e) => setDados({ ...dados, palavra: e.target.value })} />}
            </Campo>
            <Campo rotulo="Classe gramatical">
              {(p) => (
                <select {...p} value={dados.classe_gramatical_id ?? ""} onChange={(e) => setDados({ ...dados, classe_gramatical_id: e.target.value ? Number(e.target.value) : null })}>
                  <option value="">—</option>
                  {catalogo?.classes_gramaticais.map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
                </select>
              )}
            </Campo>
            <Campo rotulo="Assunto">
              {(p) => (
                <select {...p} value={dados.assunto_id ?? ""} onChange={(e) => setDados({ ...dados, assunto_id: e.target.value ? Number(e.target.value) : null })}>
                  <option value="">Nenhum</option>
                  {catalogo?.assuntos.map((a) => <option key={a.id} value={a.id}>{a.nome}</option>)}
                </select>
              )}
            </Campo>
          </div>
          <Campo rotulo="Acepção" obrigatorio>
            {(p) => <textarea {...p} rows={3} value={dados.acepcao} onChange={(e) => setDados({ ...dados, acepcao: e.target.value })} />}
          </Campo>
          <div className="linha">
            <Campo rotulo="Imagem ilustrativa" dica="JPG, PNG ou WEBP até 5 MB.">
              {(p) => <input {...p} type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => trocarImagem(e.target.files?.[0])} />}
            </Campo>
            <Campo rotulo="Texto alternativo da imagem">
              {(p) => <input {...p} value={dados.imagem_alt} onChange={(e) => setDados({ ...dados, imagem_alt: e.target.value })} />}
            </Campo>
          </div>
          {verbete.imagem && <img src={verbete.imagem} alt={verbete.imagem_alt ?? ""} className="miniatura" />}
          <div className="barra-acoes">
            <button type="button" className="botao botao-perigo" onClick={excluir}>Excluir verbete</button>
            <button className="botao botao-primario">Salvar verbete</button>
          </div>
        </fieldset>
      </form>

      <section aria-labelledby="t-sinais-ed">
        <h2 id="t-sinais-ed">Sinais e variações</h2>
        {verbete.sinais.map((s) => (
          <FormSinal key={`${s.id}-${s.padrao}`} sinal={s} aoMudar={carregar} setErro={setErro} />
        ))}
      </section>

      <section aria-labelledby="t-hist">
        <h2 id="t-hist">Histórico de alterações</h2>
        {historico.length === 0 ? (
          <p className="vazio">Sem registros.</p>
        ) : (
          <table className="tabela">
            <thead>
              <tr>
                <th scope="col">Quando</th>
                <th scope="col">Quem</th>
                <th scope="col">O quê</th>
              </tr>
            </thead>
            <tbody>
              {historico.map((h) => (
                <tr key={h.id}>
                  <td>{formatarData(h.data)}</td>
                  <td>{h.autor ?? "—"}</td>
                  <td>{h.descricao}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
