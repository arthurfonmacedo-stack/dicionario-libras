export type Papel = "COLABORADOR" | "CURADOR" | "ADMINISTRADOR";
export type StatusProposta =
  | "RASCUNHO"
  | "PENDENTE"
  | "AJUSTES_SOLICITADOS"
  | "APROVADA"
  | "REJEITADA"
  | "CANCELADA";
export type TipoProposta = "NOVO_VERBETE" | "VARIACAO";
export type Decisao = "APROVAR" | "PEDIR_AJUSTES" | "REJEITAR";
export type StatusVideo = "PROCESSANDO" | "PRONTO" | "ERRO" | "REMOVIDO";

export interface Usuario {
  id: number;
  nome: string;
  email: string;
  papeis: Papel[];
}

export interface ItemLista {
  id: number;
  nome: string;
}

export interface Regiao {
  id: number;
  sigla: string;
  nome: string;
}

export interface ConfiguracaoMao {
  id: number;
  codigo: string;
  descricao: string;
  imagem: string | null;
}

export interface Catalogo {
  regioes: Regiao[];
  assuntos: ItemLista[];
  classes_gramaticais: ItemLista[];
  configuracoes_mao: ConfiguracaoMao[];
}

export interface VideoInfo {
  id: number;
  status: StatusVideo;
  url: string | null;
  erro: string | null;
}

export interface Sinal {
  id: number;
  regiao: Regiao;
  padrao: boolean;
  configuracao_mao: ConfiguracaoMao | null;
  exemplo: string | null;
  exemplo_libras: string | null;
  descricao: string | null;
  video: VideoInfo | null;
}

export interface VerbeteResumo {
  id: number;
  palavra: string;
  acepcao: string;
  assunto: string | null;
  classe_gramatical: string | null;
  total_sinais: number;
  regioes: string[];
}

export interface Verbete {
  id: number;
  palavra: string;
  acepcao: string;
  assunto: ItemLista | null;
  classe_gramatical: ItemLista | null;
  imagem: string | null;
  imagem_alt: string | null;
  sinais: Sinal[];
}

export interface Historico {
  id: number;
  data: string;
  acao: string;
  descricao: string;
  autor: string | null;
}

export interface Avaliacao {
  id: number;
  decisao: Decisao;
  comentario: string | null;
  data: string;
  curador: string | null;
}

export interface Consentimento {
  nome_titular: string;
  maior_de_idade: boolean;
  nome_responsavel: string | null;
  versao_termo: string;
  data_aceite: string;
  revogado: boolean;
}

export interface CamposProposta {
  palavra?: string | null;
  acepcao?: string | null;
  classe_gramatical_id?: number | null;
  assunto_id?: number | null;
  regiao_id?: number | null;
  configuracao_mao_id?: number | null;
  exemplo?: string | null;
  exemplo_libras?: string | null;
  descricao?: string | null;
  imagem_alt?: string | null;
}

export interface Proposta {
  id: number;
  tipo: TipoProposta;
  status: StatusProposta;
  autor: string | null;
  autor_id: number | null;
  verbete_existente: VerbeteResumo | null;
  palavra: string | null;
  acepcao: string | null;
  classe_gramatical: ItemLista | null;
  assunto: ItemLista | null;
  regiao: Regiao | null;
  configuracao_mao: ConfiguracaoMao | null;
  exemplo: string | null;
  exemplo_libras: string | null;
  descricao: string | null;
  imagem: string | null;
  imagem_alt: string | null;
  video: VideoInfo | null;
  consentimento: Consentimento | null;
  avaliacoes: Avaliacao[];
  sinal_publicado_verbete_id: number | null;
  criado_em: string;
  enviado_em: string | null;
  atualizado_em: string;
  pendencias: string[];
}

export interface Notificacao {
  id: number;
  mensagem: string;
  link: string | null;
  lida: boolean;
  criada_em: string;
}

export const ROTULO_STATUS: Record<StatusProposta, string> = {
  RASCUNHO: "Rascunho",
  PENDENTE: "Aguardando curadoria",
  AJUSTES_SOLICITADOS: "Ajustes solicitados",
  APROVADA: "Aprovada",
  REJEITADA: "Rejeitada",
  CANCELADA: "Cancelada",
};

export const ROTULO_DECISAO: Record<Decisao, string> = {
  APROVAR: "Aprovada",
  PEDIR_AJUSTES: "Ajustes pedidos",
  REJEITAR: "Rejeitada",
};

export const EDITAVEIS: StatusProposta[] = ["RASCUNHO", "AJUSTES_SOLICITADOS"];
