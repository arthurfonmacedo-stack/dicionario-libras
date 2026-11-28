import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api } from "../api";
import { Aviso, Campo, Carregando, PlayerSinal, SemVideo, Titulo, usePagina } from "../componentes";
import { useApp } from "../contexto";
import { EDITAVEIS, type CamposProposta, type Proposta, type TipoProposta, type VerbeteResumo } from "../tipos";

type Etapa = "dados" | "video" | "revisar";
const ETAPAS: { id: Etapa; nome: string }[] = [
  { id: "dados", nome: "Dados do sinal" },
  { id: "video", nome: "Termo e vídeo" },
  { id: "revisar", nome: "Revisar e enviar" },
];

const FORMATOS = ["mp4", "webm", "mov", "mkv", "avi"];
const MAX_MB = 50;

function camposDe(p: Proposta): CamposProposta {
  return {
    palavra: p.palavra,
    acepcao: p.acepcao,
    classe_gramatical_id: p.classe_gramatical?.id ?? null,
    assunto_id: p.assunto?.id ?? null,
    regiao_id: p.regiao?.id ?? null,
    configuracao_mao_id: p.configuracao_mao?.id ?? null,
    exemplo: p.exemplo,
    exemplo_libras: p.exemplo_libras,
    descricao: p.descricao,
    imagem_alt: p.imagem_alt,
  };
}

function Etapas({ atual }: { atual: Etapa }) {
  const indice = ETAPAS.findIndex((e) => e.id === atual);
  return (
    <ol className="etapas" aria-label="Etapas da proposta">
      {ETAPAS.map((e, i) => (
        <li key={e.id} className={i < indice ? "feita" : i === indice ? "atual" : ""} aria-current={i === indice ? "step" : undefined}>
          <span className="etapa-numero" aria-hidden="true">
            {i < indice ? "✓" : i + 1}
          </span>
          {e.nome}
          {i < indice && <span className="visualmente-oculto"> (concluída)</span>}
        </li>
      ))}
    </ol>
  );
}

export default function Propor() {
  const { id } = useParams();
  const [busca] = useSearchParams();
  const navegar = useNavigate();
  const editando = id !== undefined;
  usePagina(editando ? "Corrigir proposta" : "Propor sinal");

  const [proposta, setProposta] = useState<Proposta | null>(null);
  const [tipo, setTipo] = useState<TipoProposta>("NOVO_VERBETE");
  const [base, setBase] = useState<VerbeteResumo | null>(null);
  const [campos, setCampos] = useState<CamposProposta>({});
  const [etapa, setEtapa] = useState<Etapa>("dados");
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState("");

  useEffect(() => {
    const variacao = busca.get("variacao");
    const carregar = async () => {
      if (editando) {
        const p = await api.proposta(Number(id));
        setProposta(p);
        setTipo(p.tipo);
        setBase(p.verbete_existente);
        setCampos(camposDe(p));
      } else if (variacao) {
        const v = await api.verbete(Number(variacao));
        setTipo("VARIACAO");
        setBase({ id: v.id, palavra: v.palavra, acepcao: v.acepcao, assunto: null, classe_gramatical: null, total_sinais: v.sinais.length, regioes: [] });
      }
    };
    carregar()
      .catch((e: Error) => setErro(e.message))
      .finally(() => setCarregando(false));
  }, [id, editando, busca]);

  if (carregando) return <Carregando />;
  if (editando && proposta && !EDITAVEIS.includes(proposta.status)) {
    return (
      <Aviso tipo="alerta">
        Esta proposta não pode mais ser alterada. <Link to={`/minhas-propostas/${proposta.id}`}>Ver proposta</Link>.
      </Aviso>
    );
  }

  const ultimoPedido = proposta?.avaliacoes.filter((a) => a.decisao === "PEDIR_AJUSTES").slice(-1)[0];

  return (
    <div className="cartao">
      <Titulo>{editando ? `Corrigir proposta #${id}` : "Propor um sinal"}</Titulo>
      {ultimoPedido && proposta?.status === "AJUSTES_SOLICITADOS" && (
        <Aviso tipo="alerta">
          <strong>Ajustes pedidos pelo curador:</strong> {ultimoPedido.comentario}
        </Aviso>
      )}
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      <Etapas atual={etapa} />

      {etapa === "dados" && (
        <EtapaDados
          proposta={proposta}
          tipo={tipo}
          base={base}
          campos={campos}
          setTipo={setTipo}
          setBase={setBase}
          setCampos={setCampos}
          aoSalvar={(p) => {
            setProposta(p);
            if (!editando) window.history.replaceState(null, "", `/propostas/${p.id}/editar`);
            setEtapa("video");
          }}
        />
      )}
      {etapa === "video" && proposta && (
        <EtapaVideo
          proposta={proposta}
          aoVoltar={() => setEtapa("dados")}
          aoConcluir={(p) => {
            setProposta(p);
            setEtapa("revisar");
          }}
        />
      )}
      {etapa === "revisar" && proposta && (
        <EtapaRevisar
          proposta={proposta}
          setProposta={setProposta}
          aoVoltar={() => setEtapa("video")}
          aoEnviar={(p) => navegar(`/minhas-propostas/${p.id}`, { state: { enviada: true } })}
        />
      )}
    </div>
  );
}

// ---------------------------------------------------------------- etapa 1

interface PropsDados {
  proposta: Proposta | null;
  tipo: TipoProposta;
  base: VerbeteResumo | null;
  campos: CamposProposta;
  setTipo: (t: TipoProposta) => void;
  setBase: (b: VerbeteResumo | null) => void;
  setCampos: (c: CamposProposta) => void;
  aoSalvar: (p: Proposta) => void;
}

function EtapaDados({ proposta, tipo, base, campos, setTipo, setBase, setCampos, aoSalvar }: PropsDados) {
  const { catalogo } = useApp();
  const [existentes, setExistentes] = useState<VerbeteResumo[]>([]);
  const [outroSentido, setOutroSentido] = useState(false);
  const [erros, setErros] = useState<Record<string, string>>({});
  const [erro, setErro] = useState("");
  const [salvando, setSalvando] = useState(false);
  const variacao = tipo === "VARIACAO";

  const set = (k: keyof CamposProposta, v: string) => {
    const numerico = k.endsWith("_id");
    setCampos({ ...campos, [k]: v === "" ? null : numerico ? Number(v) : v });
  };
  const txt = (k: keyof CamposProposta) => (campos[k] as string | null | undefined) ?? "";

  // Extensão 3a: avisa quando a palavra já existe no dicionário.
  const conferirPalavra = async () => {
    const palavra = txt("palavra").trim();
    setOutroSentido(false);
    setExistentes(palavra ? await api.mesmaPalavra(palavra).catch(() => []) : []);
  };

  const validar = (): boolean => {
    const e: Record<string, string> = {};
    if (!variacao) {
      if (!txt("palavra").trim()) e.palavra = "Informe a palavra em português.";
      if (!txt("acepcao").trim()) e.acepcao = "Explique o significado.";
      if (!campos.classe_gramatical_id) e.classe = "Escolha a classe gramatical.";
    }
    if (!campos.regiao_id) e.regiao = "Escolha a região onde o sinal é usado.";
    if (!campos.configuracao_mao_id) e.mao = "Escolha a configuração de mão.";
    if (!txt("descricao").trim()) e.descricao = "Descreva como o sinal é feito.";
    setErros(e);
    return Object.keys(e).length === 0;
  };

  const salvar = async (ev: FormEvent) => {
    ev.preventDefault();
    setErro("");
    if (!validar()) {
      setErro("Há campos para corrigir no formulário.");
      return;
    }
    if (!variacao && existentes.length > 0 && !outroSentido) {
      setErro("Esta palavra já existe. Indique se é uma variação ou um sentido diferente.");
      document.getElementById("aviso-existentes")?.focus();
      return;
    }
    setSalvando(true);
    try {
      const dados = variacao
        ? { ...campos, palavra: null, acepcao: null, classe_gramatical_id: null, assunto_id: null, imagem_alt: null }
        : campos;
      const p = proposta ? await api.atualizarProposta(proposta.id, dados) : await api.criarProposta(tipo, base?.id ?? null, dados);
      aoSalvar(p);
    } catch (e) {
      setErro((e as Error).message);
    } finally {
      setSalvando(false);
    }
  };

  if (!catalogo) return <Carregando />;

  return (
    <form onSubmit={salvar} noValidate>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}

      {variacao && base ? (
        <div className="destaque">
          <p className="destaque-rotulo">Variação de</p>
          <p>
            <strong>{base.palavra}</strong> — {base.acepcao}
          </p>
          {!proposta && (
            <button type="button" className="botao botao-fantasma" onClick={() => { setTipo("NOVO_VERBETE"); setBase(null); }}>
              Não é variação: propor verbete novo
            </button>
          )}
        </div>
      ) : (
        <fieldset>
          <legend>Verbete</legend>
          <Campo rotulo="Palavra em português" obrigatorio erro={erros.palavra}>
            {(p) => <input {...p} value={txt("palavra")} onChange={(e) => set("palavra", e.target.value)} onBlur={conferirPalavra} disabled={!!proposta && proposta.status !== "RASCUNHO"} />}
          </Campo>
          {existentes.length > 0 && !proposta && (
            <div className="destaque destaque-alerta" id="aviso-existentes" tabIndex={-1}>
              <p>
                <strong>“{txt("palavra").toUpperCase()}” já está no dicionário.</strong> Se o sentido é o mesmo, proponha
                uma <em>variação</em>. Se é outro sentido (como “banco” de sentar e “banco” financeiro), continue como
                verbete novo.
              </p>
              <ul className="lista-simples">
                {existentes.map((v) => (
                  <li key={v.id}>
                    <span>
                      <strong>{v.palavra}</strong>: {v.acepcao}
                    </span>
                    <button type="button" className="botao" onClick={() => { setTipo("VARIACAO"); setBase(v); }}>
                      Mesmo sentido: propor variação
                    </button>
                  </li>
                ))}
              </ul>
              <label className="alternador">
                <input type="checkbox" checked={outroSentido} onChange={(e) => setOutroSentido(e.target.checked)} /> É um
                sentido diferente: continuar como verbete novo
              </label>
            </div>
          )}
          <Campo rotulo="Acepção (significado)" obrigatorio erro={erros.acepcao}>
            {(p) => <textarea {...p} rows={3} value={txt("acepcao")} onChange={(e) => set("acepcao", e.target.value)} />}
          </Campo>
          <div className="linha">
            <Campo rotulo="Classe gramatical" obrigatorio erro={erros.classe}>
              {(p) => (
                <select {...p} value={campos.classe_gramatical_id ?? ""} onChange={(e) => set("classe_gramatical_id", e.target.value)}>
                  <option value="">Selecione…</option>
                  {catalogo.classes_gramaticais.map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
                </select>
              )}
            </Campo>
            <Campo rotulo="Assunto">
              {(p) => (
                <select {...p} value={campos.assunto_id ?? ""} onChange={(e) => set("assunto_id", e.target.value)}>
                  <option value="">Nenhum</option>
                  {catalogo.assuntos.map((a) => <option key={a.id} value={a.id}>{a.nome}</option>)}
                </select>
              )}
            </Campo>
          </div>
        </fieldset>
      )}

      <fieldset>
        <legend>Sinal</legend>
        <div className="linha">
          <Campo rotulo="Região" dica="Use “Nacional” se o sinal é usado em todo o país." obrigatorio erro={erros.regiao}>
            {(p) => (
              <select {...p} value={campos.regiao_id ?? ""} onChange={(e) => set("regiao_id", e.target.value)}>
                <option value="">Selecione…</option>
                {catalogo.regioes.map((r) => <option key={r.id} value={r.id}>{r.nome}</option>)}
              </select>
            )}
          </Campo>
          <Campo rotulo="Configuração de mão" obrigatorio erro={erros.mao}>
            {(p) => (
              <select {...p} value={campos.configuracao_mao_id ?? ""} onChange={(e) => set("configuracao_mao_id", e.target.value)}>
                <option value="">Selecione…</option>
                {catalogo.configuracoes_mao.map((m) => <option key={m.id} value={m.id}>{m.codigo} — {m.descricao}</option>)}
              </select>
            )}
          </Campo>
        </div>
        <Campo rotulo="Como fazer o sinal" dica="Descrição em texto do movimento. Ela acompanha o vídeo para quem não consegue vê-lo." obrigatorio erro={erros.descricao}>
          {(p) => <textarea {...p} rows={3} value={txt("descricao")} onChange={(e) => set("descricao", e.target.value)} />}
        </Campo>
        <div className="linha">
          <Campo rotulo="Exemplo em português">
            {(p) => <input {...p} value={txt("exemplo")} onChange={(e) => set("exemplo", e.target.value)} />}
          </Campo>
          <Campo rotulo="Exemplo em Libras (glosa)" dica="Ex.: MEU PAI TRABALHAR HOSPITAL">
            {(p) => <input {...p} value={txt("exemplo_libras")} onChange={(e) => set("exemplo_libras", e.target.value)} />}
          </Campo>
        </div>
      </fieldset>

      <div className="barra-acoes">
        <span />
        <button className="botao botao-primario" disabled={salvando}>
          {salvando ? "Salvando…" : "Salvar e continuar →"}
        </button>
      </div>
    </form>
  );
}

// ---------------------------------------------------------------- etapa 2

function EtapaVideo({ proposta, aoVoltar, aoConcluir }: { proposta: Proposta; aoVoltar: () => void; aoConcluir: (p: Proposta) => void }) {
  const temVideo = !!proposta.video && proposta.video.status !== "REMOVIDO";
  const [trocar, setTrocar] = useState(!temVideo);
  const [termo, setTermo] = useState("");
  const [titular, setTitular] = useState("");
  const [maior, setMaior] = useState<boolean | null>(null);
  const [responsavel, setResponsavel] = useState("");
  const [aceiteResponsavel, setAceiteResponsavel] = useState(false);
  const [aceite, setAceite] = useState(false);
  const [arquivo, setArquivo] = useState<File | null>(null);
  const [progresso, setProgresso] = useState<number | null>(null);
  const [erro, setErro] = useState("");
  const entrada = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api.termo().then((t) => setTermo(t.texto)).catch(() => setTermo(""));
  }, []);

  const escolher = (f: File | undefined) => {
    setErro("");
    setArquivo(null);
    if (!f) return;
    const ext = f.name.split(".").pop()?.toLowerCase() ?? "";
    if (!FORMATOS.includes(ext)) {
      setErro(`Formato “${ext || "desconhecido"}” não aceito. Use ${FORMATOS.join(", ").toUpperCase()}.`);
      return;
    }
    if (f.size > MAX_MB * 1024 * 1024) {
      setErro(`O vídeo tem ${(f.size / 1024 / 1024).toFixed(1)} MB. O máximo é ${MAX_MB} MB.`);
      return;
    }
    setArquivo(f);
  };

  const consentimentoOk = aceite && titular.trim() !== "" && maior !== null && (maior || (responsavel.trim() !== "" && aceiteResponsavel));

  const enviar = async (e: FormEvent) => {
    e.preventDefault();
    setErro("");
    if (!consentimentoOk) {
      setErro("Preencha os dados da pessoa filmada e aceite o termo antes de enviar o vídeo.");
      return;
    }
    if (!arquivo) {
      setErro("Escolha o arquivo do vídeo.");
      return;
    }
    setProgresso(0);
    try {
      const p = await api.enviarVideo(
        proposta.id,
        arquivo,
        { aceite_termo: aceite, nome_titular: titular, maior_de_idade: !!maior, nome_responsavel: responsavel, aceite_responsavel: aceiteResponsavel },
        setProgresso,
      );
      aoConcluir(p);
    } catch (err) {
      setErro((err as Error).message);
      setProgresso(null);
    }
  };

  if (!trocar) {
    return (
      <div>
        <h2>Vídeo atual</h2>
        {proposta.video?.url ? <PlayerSinal url={proposta.video.url} rotulo="Vídeo enviado" /> : <SemVideo texto="Vídeo em processamento." />}
        {proposta.consentimento && (
          <p className="dica">
            Pessoa filmada: {proposta.consentimento.nome_titular}
            {proposta.consentimento.nome_responsavel && ` (responsável: ${proposta.consentimento.nome_responsavel})`}.
          </p>
        )}
        <div className="barra-acoes">
          <button type="button" className="botao" onClick={aoVoltar}>← Voltar</button>
          <span className="grupo-botoes">
            <button type="button" className="botao" onClick={() => setTrocar(true)}>Trocar vídeo</button>
            <button type="button" className="botao botao-primario" onClick={() => aoConcluir(proposta)}>Manter vídeo e continuar →</button>
          </span>
        </div>
      </div>
    );
  }

  return (
    <form onSubmit={enviar} noValidate>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      <fieldset>
        <legend>Termo de uso de imagem</legend>
        <div className="termo" tabIndex={0} aria-label="Texto do termo de uso de imagem">
          {termo.split("\n").map((linha, i) => (linha ? <p key={i}>{linha}</p> : null))}
        </div>
        <Campo rotulo="Nome da pessoa que aparece no vídeo" obrigatorio dica="O consentimento é registrado no nome dela, mesmo que outra pessoa envie.">
          {(p) => <input {...p} value={titular} onChange={(e) => setTitular(e.target.value)} />}
        </Campo>
        <div className="campo" role="radiogroup" aria-labelledby="rot-idade">
          <p id="rot-idade" className="rotulo">
            A pessoa filmada tem 18 anos ou mais? <span className="obrigatorio">(obrigatório)</span>
          </p>
          <label className="alternador">
            <input type="radio" name="idade" checked={maior === true} onChange={() => setMaior(true)} /> Sim, é maior de idade
          </label>
          <label className="alternador">
            <input type="radio" name="idade" checked={maior === false} onChange={() => setMaior(false)} /> Não, é menor de idade
          </label>
        </div>
        {maior === false && (
          <div className="destaque destaque-alerta">
            <p>Para menores de 18 anos é preciso a autorização do responsável legal.</p>
            <Campo rotulo="Nome do responsável legal" obrigatorio>
              {(p) => <input {...p} value={responsavel} onChange={(e) => setResponsavel(e.target.value)} />}
            </Campo>
            <label className="alternador">
              <input type="checkbox" checked={aceiteResponsavel} onChange={(e) => setAceiteResponsavel(e.target.checked)} /> O responsável legal leu o
              termo e autorizou o uso da imagem
            </label>
          </div>
        )}
        <label className="alternador aceite">
          <input type="checkbox" checked={aceite} onChange={(e) => setAceite(e.target.checked)} /> Li o termo e declaro ter a autorização
          da pessoa que aparece no vídeo
        </label>
      </fieldset>

      <fieldset disabled={!consentimentoOk}>
        <legend>Vídeo do sinal</legend>
        {!consentimentoOk && <p className="dica">O envio do vídeo é liberado depois que o termo for aceito.</p>}
        <Campo rotulo="Arquivo de vídeo" obrigatorio dica={`MP4, WEBM, MOV, MKV ou AVI, até ${MAX_MB} MB. O vídeo é convertido para MP4 em até 720p, sem áudio.`}>
          {(p) => <input {...p} ref={entrada} type="file" accept="video/*" onChange={(e) => escolher(e.target.files?.[0])} />}
        </Campo>
        {arquivo && (
          <p className="dica">
            Selecionado: {arquivo.name} ({(arquivo.size / 1024 / 1024).toFixed(1)} MB)
          </p>
        )}
        {progresso !== null && (
          <div className="progresso">
            <label htmlFor="barra-upload">Enviando vídeo: {progresso}%</label>
            <progress id="barra-upload" max={100} value={progresso} />
          </div>
        )}
      </fieldset>

      <div className="barra-acoes">
        <button type="button" className="botao" onClick={temVideo ? () => setTrocar(false) : aoVoltar}>
          ← {temVideo ? "Manter o vídeo atual" : "Voltar"}
        </button>
        <button className="botao botao-primario" disabled={progresso !== null || !consentimentoOk || !arquivo}>
          Enviar vídeo e continuar →
        </button>
      </div>
    </form>
  );
}

// ---------------------------------------------------------------- etapa 3

function EtapaRevisar({
  proposta,
  setProposta,
  aoVoltar,
  aoEnviar,
}: {
  proposta: Proposta;
  setProposta: (p: Proposta) => void;
  aoVoltar: () => void;
  aoEnviar: (p: Proposta) => void;
}) {
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const processando = proposta.video?.status === "PROCESSANDO";

  // Acompanha a conversão do vídeo, que roda em segundo plano no servidor.
  useEffect(() => {
    if (!processando) return;
    const t = window.setInterval(() => api.proposta(proposta.id).then(setProposta).catch(() => undefined), 2000);
    return () => window.clearInterval(t);
  }, [processando, proposta.id, setProposta]);

  const enviarImagem = async (f: File | undefined) => {
    if (!f) return;
    setErro("");
    try {
      setProposta(await api.enviarImagemProposta(proposta.id, f));
    } catch (e) {
      setErro((e as Error).message);
    }
  };

  const enviar = async () => {
    setErro("");
    setEnviando(true);
    try {
      aoEnviar(await api.enviarProposta(proposta.id));
    } catch (e) {
      setErro((e as Error).message);
      setEnviando(false);
    }
  };

  const variacao = proposta.tipo === "VARIACAO";
  return (
    <div>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      <div className="revisao">
        <div>
          {proposta.video?.url ? (
            <PlayerSinal url={proposta.video.url} rotulo="Vídeo do sinal proposto" />
          ) : proposta.video?.status === "ERRO" ? (
            <Aviso tipo="erro">{proposta.video.erro} Volte e envie outro vídeo.</Aviso>
          ) : (
            <Carregando texto="Processando o vídeo… isso pode levar alguns segundos." />
          )}
        </div>
        <dl className="ficha">
          <div>
            <dt>Tipo</dt>
            <dd>{variacao ? `Variação de ${proposta.verbete_existente?.palavra}` : "Verbete novo"}</dd>
          </div>
          {!variacao && (
            <>
              <div><dt>Palavra</dt><dd>{proposta.palavra}</dd></div>
              <div className="ficha-larga"><dt>Acepção</dt><dd>{proposta.acepcao}</dd></div>
              <div><dt>Classe gramatical</dt><dd>{proposta.classe_gramatical?.nome ?? "—"}</dd></div>
              <div><dt>Assunto</dt><dd>{proposta.assunto?.nome ?? "—"}</dd></div>
            </>
          )}
          <div><dt>Região</dt><dd>{proposta.regiao?.nome ?? "—"}</dd></div>
          <div><dt>Configuração de mão</dt><dd>{proposta.configuracao_mao ? `${proposta.configuracao_mao.codigo} — ${proposta.configuracao_mao.descricao}` : "—"}</dd></div>
          <div className="ficha-larga"><dt>Como fazer o sinal</dt><dd>{proposta.descricao ?? "—"}</dd></div>
          <div><dt>Exemplo</dt><dd>{proposta.exemplo ?? "—"}</dd></div>
          <div><dt>Exemplo em Libras</dt><dd className="glosa">{proposta.exemplo_libras ?? "—"}</dd></div>
          {proposta.consentimento && (
            <div className="ficha-larga">
              <dt>Consentimento</dt>
              <dd>
                {proposta.consentimento.nome_titular}
                {proposta.consentimento.maior_de_idade ? " (maior de idade)" : ` (menor; responsável: ${proposta.consentimento.nome_responsavel})`} — termo v
                {proposta.consentimento.versao_termo}
              </dd>
            </div>
          )}
        </dl>
      </div>

      {!variacao && (
        <fieldset>
          <legend>Imagem ilustrativa (opcional)</legend>
          <p className="dica">Uma foto ou desenho do significado, como no dicionário do INES. JPG, PNG ou WEBP até 5 MB.</p>
          {proposta.imagem && <img src={proposta.imagem} alt={proposta.imagem_alt ?? ""} className="miniatura" />}
          <Campo rotulo={proposta.imagem ? "Trocar imagem" : "Arquivo de imagem"}>
            {(p) => <input {...p} type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => enviarImagem(e.target.files?.[0])} />}
          </Campo>
          {proposta.imagem && (
            <Campo rotulo="Texto alternativo da imagem" dica="Descreva a imagem para quem usa leitor de tela.">
              {(p) => (
                <input
                  {...p}
                  defaultValue={proposta.imagem_alt ?? ""}
                  onBlur={(e) => api.atualizarProposta(proposta.id, { imagem_alt: e.target.value }).then(setProposta).catch((er: Error) => setErro(er.message))}
                />
              )}
            </Campo>
          )}
        </fieldset>
      )}

      {proposta.pendencias.length > 0 && (
        <Aviso tipo="alerta">
          Antes de enviar, falta: {proposta.pendencias.join(", ")}.
        </Aviso>
      )}

      <div className="barra-acoes">
        <button type="button" className="botao" onClick={aoVoltar}>← Voltar</button>
        <button type="button" className="botao botao-primario" onClick={enviar} disabled={enviando || proposta.pendencias.length > 0}>
          {enviando ? "Enviando…" : proposta.status === "AJUSTES_SOLICITADOS" ? "Reenviar para curadoria" : "Enviar para curadoria"}
        </button>
      </div>
    </div>
  );
}
