from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, PlainSerializer

from .models import Decisao, Papel, StatusProposta, StatusVideo, TipoProposta


def _utc(d: datetime) -> str:
    # O SQLite devolve datas sem fuso; elas foram gravadas em UTC.
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).isoformat()


DataHora = Annotated[datetime, PlainSerializer(_utc, return_type=str)]


class Esquema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def url_midia(caminho: str | None) -> str | None:
    return f"/media/{caminho}" if caminho else None


# ---------------------------------------------------------------- auth


class CadastroIn(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=72)


class LoginIn(BaseModel):
    email: str = Field(max_length=254)  # sem validar formato: as contas de teste usam o domínio .test
    senha: str


class UsuarioOut(Esquema):
    id: int
    nome: str
    email: str
    papeis: list[Papel]


class TokenOut(BaseModel):
    token: str
    usuario: UsuarioOut


# ---------------------------------------------------------------- listas auxiliares


class ItemLista(Esquema):
    id: int
    nome: str


class RegiaoOut(Esquema):
    id: int
    sigla: str
    nome: str


class ConfiguracaoMaoOut(Esquema):
    id: int
    codigo: str
    descricao: str
    imagem: str | None = None


class CatalogoOut(BaseModel):
    regioes: list[RegiaoOut]
    assuntos: list[ItemLista]
    classes_gramaticais: list[ItemLista]
    configuracoes_mao: list[ConfiguracaoMaoOut]


# ---------------------------------------------------------------- dicionário


class VideoOut(BaseModel):
    id: int
    status: StatusVideo
    url: str | None
    erro: str | None = None


class SinalOut(BaseModel):
    id: int
    regiao: RegiaoOut
    padrao: bool
    configuracao_mao: ConfiguracaoMaoOut | None
    exemplo: str | None
    exemplo_libras: str | None
    descricao: str | None
    video: VideoOut | None


class VerbeteResumo(BaseModel):
    id: int
    palavra: str
    acepcao: str
    assunto: str | None
    classe_gramatical: str | None
    total_sinais: int
    regioes: list[str]


class VerbeteOut(BaseModel):
    id: int
    palavra: str
    acepcao: str
    assunto: ItemLista | None
    classe_gramatical: ItemLista | None
    imagem: str | None
    imagem_alt: str | None
    sinais: list[SinalOut]


class BuscaOut(BaseModel):
    total: int
    itens: list[VerbeteResumo]


class VerbeteEdicao(BaseModel):
    palavra: str | None = Field(default=None, min_length=1, max_length=120)
    acepcao: str | None = Field(default=None, min_length=1)
    classe_gramatical_id: int | None = None
    assunto_id: int | None = None
    imagem_alt: str | None = None


class SinalEdicao(BaseModel):
    regiao_id: int | None = None
    configuracao_mao_id: int | None = None
    exemplo: str | None = None
    exemplo_libras: str | None = None
    descricao: str | None = None


class HistoricoOut(BaseModel):
    id: int
    data: DataHora
    acao: str
    descricao: str
    autor: str | None


# ---------------------------------------------------------------- propostas


class PropostaCampos(BaseModel):
    palavra: str | None = Field(default=None, max_length=120)
    acepcao: str | None = None
    classe_gramatical_id: int | None = None
    assunto_id: int | None = None
    regiao_id: int | None = None
    configuracao_mao_id: int | None = None
    exemplo: str | None = None
    exemplo_libras: str | None = None
    descricao: str | None = None
    imagem_alt: str | None = Field(default=None, max_length=200)


class PropostaNova(PropostaCampos):
    tipo: TipoProposta
    verbete_existente_id: int | None = None


class ConsentimentoOut(BaseModel):
    nome_titular: str
    maior_de_idade: bool
    nome_responsavel: str | None
    versao_termo: str
    data_aceite: DataHora
    revogado: bool


class AvaliacaoOut(BaseModel):
    id: int
    decisao: Decisao
    comentario: str | None
    data: DataHora
    curador: str | None


class PropostaOut(BaseModel):
    id: int
    tipo: TipoProposta
    status: StatusProposta
    autor: str | None
    autor_id: int | None
    verbete_existente: VerbeteResumo | None
    palavra: str | None
    acepcao: str | None
    classe_gramatical: ItemLista | None
    assunto: ItemLista | None
    regiao: RegiaoOut | None
    configuracao_mao: ConfiguracaoMaoOut | None
    exemplo: str | None
    exemplo_libras: str | None
    descricao: str | None
    imagem: str | None
    imagem_alt: str | None
    video: VideoOut | None
    consentimento: ConsentimentoOut | None
    avaliacoes: list[AvaliacaoOut]
    sinal_publicado_verbete_id: int | None
    criado_em: DataHora
    enviado_em: DataHora | None
    atualizado_em: DataHora
    pendencias: list[str]


class AvaliacaoIn(BaseModel):
    decisao: Decisao
    comentario: str | None = None


class TermoOut(BaseModel):
    versao: str
    texto: str


# ---------------------------------------------------------------- notificações


class NotificacaoOut(Esquema):
    id: int
    mensagem: str
    link: str | None
    lida: bool
    criada_em: DataHora
