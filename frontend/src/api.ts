import type {
  CamposProposta,
  Catalogo,
  Decisao,
  Historico,
  Notificacao,
  Proposta,
  Sinal,
  TipoProposta,
  Usuario,
  Verbete,
  VerbeteResumo,
} from "./tipos";

const CHAVE_TOKEN = "libras.token";

export const token = {
  ler: () => localStorage.getItem(CHAVE_TOKEN),
  salvar: (t: string) => localStorage.setItem(CHAVE_TOKEN, t),
  apagar: () => localStorage.removeItem(CHAVE_TOKEN),
};

export class ErroApi extends Error {
  constructor(
    public status: number,
    mensagem: string,
  ) {
    super(mensagem);
  }
}

function mensagemDeErro(status: number, corpo: unknown): string {
  const detalhe = (corpo as { detail?: unknown } | null)?.detail;
  if (typeof detalhe === "string") return detalhe;
  if (Array.isArray(detalhe)) {
    // Erros de validação do FastAPI: junta as mensagens dos campos.
    return detalhe
      .map((d: { loc?: string[]; msg?: string }) => `${d.loc?.slice(-1)[0] ?? "campo"}: ${d.msg}`)
      .join("; ");
  }
  if (status === 0) return "Não foi possível falar com o servidor. Verifique a conexão.";
  return `Erro inesperado (${status}).`;
}

async function pedir<T>(metodo: string, caminho: string, corpo?: unknown): Promise<T> {
  const cabecalhos: Record<string, string> = {};
  const t = token.ler();
  if (t) cabecalhos.Authorization = `Bearer ${t}`;
  let body: BodyInit | undefined;
  if (corpo instanceof FormData) body = corpo;
  else if (corpo !== undefined) {
    cabecalhos["Content-Type"] = "application/json";
    body = JSON.stringify(corpo);
  }
  let resposta: Response;
  try {
    resposta = await fetch(`/api${caminho}`, { method: metodo, headers: cabecalhos, body });
  } catch {
    throw new ErroApi(0, mensagemDeErro(0, null));
  }
  if (resposta.status === 204) return undefined as T;
  const dados = await resposta.json().catch(() => null);
  if (!resposta.ok) throw new ErroApi(resposta.status, mensagemDeErro(resposta.status, dados));
  return dados as T;
}

/** Upload com barra de progresso (fetch não informa progresso de envio). */
function enviarComProgresso<T>(caminho: string, form: FormData, aoProgredir: (pct: number) => void): Promise<T> {
  return new Promise((resolver, rejeitar) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `/api${caminho}`);
    const t = token.ler();
    if (t) xhr.setRequestHeader("Authorization", `Bearer ${t}`);
    xhr.upload.onprogress = (e) => e.lengthComputable && aoProgredir(Math.round((e.loaded / e.total) * 100));
    xhr.onload = () => {
      let dados: unknown = null;
      try {
        dados = JSON.parse(xhr.responseText);
      } catch {
        /* resposta sem JSON */
      }
      if (xhr.status >= 200 && xhr.status < 300) resolver(dados as T);
      else rejeitar(new ErroApi(xhr.status, mensagemDeErro(xhr.status, dados)));
    };
    xhr.onerror = () => rejeitar(new ErroApi(0, mensagemDeErro(0, null)));
    xhr.send(form);
  });
}

export interface FiltrosBusca {
  q?: string;
  campo?: "palavra" | "acepcao" | "exemplo";
  letra?: string;
  assunto_id?: number;
  configuracao_mao_id?: number;
  regiao_id?: number;
  limite?: number;
  deslocamento?: number;
}

function query(filtros: object): string {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(filtros)) if (v !== undefined && v !== "" && v !== null) p.set(k, String(v));
  const s = p.toString();
  return s ? `?${s}` : "";
}

export interface DadosConsentimento {
  aceite_termo: boolean;
  nome_titular: string;
  maior_de_idade: boolean;
  nome_responsavel?: string;
  aceite_responsavel?: boolean;
}

export const api = {
  cadastrar: (nome: string, email: string, senha: string) =>
    pedir<{ token: string; usuario: Usuario }>("POST", "/auth/cadastro", { nome, email, senha }),
  entrar: (email: string, senha: string) =>
    pedir<{ token: string; usuario: Usuario }>("POST", "/auth/login", { email, senha }),
  eu: () => pedir<Usuario>("GET", "/auth/eu"),

  catalogo: () => pedir<Catalogo>("GET", "/catalogo"),
  buscar: (f: FiltrosBusca) => pedir<{ total: number; itens: VerbeteResumo[] }>("GET", `/verbetes${query(f)}`),
  mesmaPalavra: (palavra: string) => pedir<VerbeteResumo[]>("GET", `/verbetes/mesma-palavra${query({ palavra })}`),
  verbete: (id: number) => pedir<Verbete>("GET", `/verbetes/${id}`),
  editarVerbete: (id: number, dados: object) => pedir<Verbete>("PATCH", `/verbetes/${id}`, dados),
  excluirVerbete: (id: number) => pedir<void>("DELETE", `/verbetes/${id}`),
  trocarImagemVerbete: (id: number, arquivo: File) => {
    const f = new FormData();
    f.append("arquivo", arquivo);
    return pedir<Verbete>("PUT", `/verbetes/${id}/imagem`, f);
  },
  historico: (id: number) => pedir<Historico[]>("GET", `/verbetes/${id}/historico`),
  editarSinal: (id: number, dados: object) => pedir<Sinal>("PATCH", `/sinais/${id}`, dados),
  definirPadrao: (id: number) => pedir<Sinal>("POST", `/sinais/${id}/padrao`),
  excluirSinal: (id: number) => pedir<void>("DELETE", `/sinais/${id}`),

  termo: () => pedir<{ versao: string; texto: string }>("GET", "/propostas/termo"),
  criarProposta: (tipo: TipoProposta, verbete_existente_id: number | null, campos: CamposProposta) =>
    pedir<Proposta>("POST", "/propostas", { tipo, verbete_existente_id, ...campos }),
  atualizarProposta: (id: number, campos: CamposProposta) => pedir<Proposta>("PATCH", `/propostas/${id}`, campos),
  proposta: (id: number) => pedir<Proposta>("GET", `/propostas/${id}`),
  minhasPropostas: () => pedir<Proposta[]>("GET", "/propostas/minhas"),
  pendentes: () => pedir<Proposta[]>("GET", "/propostas/pendentes"),
  enviarVideo: (id: number, arquivo: File, c: DadosConsentimento, aoProgredir: (pct: number) => void) => {
    const f = new FormData();
    f.append("arquivo", arquivo);
    f.append("aceite_termo", String(c.aceite_termo));
    f.append("nome_titular", c.nome_titular);
    f.append("maior_de_idade", String(c.maior_de_idade));
    if (!c.maior_de_idade) {
      f.append("nome_responsavel", c.nome_responsavel ?? "");
      f.append("aceite_responsavel", String(!!c.aceite_responsavel));
    }
    return enviarComProgresso<Proposta>(`/propostas/${id}/video`, f, aoProgredir);
  },
  enviarImagemProposta: (id: number, arquivo: File) => {
    const f = new FormData();
    f.append("arquivo", arquivo);
    return pedir<Proposta>("POST", `/propostas/${id}/imagem`, f);
  },
  enviarProposta: (id: number) => pedir<Proposta>("POST", `/propostas/${id}/enviar`),
  cancelarProposta: (id: number) => pedir<Proposta>("POST", `/propostas/${id}/cancelar`),
  avaliar: (id: number, decisao: Decisao, comentario: string) =>
    pedir<Proposta>("POST", `/propostas/${id}/avaliar`, { decisao, comentario }),

  notificacoes: () => pedir<Notificacao[]>("GET", "/notificacoes"),
  marcarLida: (id: number) => pedir<Notificacao>("POST", `/notificacoes/${id}/lida`),
  marcarTodasLidas: () => pedir<void>("POST", "/notificacoes/lidas"),
};
