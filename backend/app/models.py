"""Modelo de domínio (diagrama de classes do relatório, com os ajustes de docs/decisoes.md)."""

import enum
import unicodedata
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def agora() -> datetime:
    return datetime.now(timezone.utc)


def normalizar(texto: str) -> str:
    """Minúsculas e sem acento, para busca ("abobora" encontra "ABÓBORA")."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.lower().split())


def _enum(cls: type[enum.Enum]) -> Enum:
    return Enum(cls, native_enum=False, length=30)


class Papel(str, enum.Enum):
    COLABORADOR = "COLABORADOR"
    CURADOR = "CURADOR"
    ADMINISTRADOR = "ADMINISTRADOR"


class StatusProposta(str, enum.Enum):
    RASCUNHO = "RASCUNHO"
    PENDENTE = "PENDENTE"
    AJUSTES_SOLICITADOS = "AJUSTES_SOLICITADOS"
    APROVADA = "APROVADA"
    REJEITADA = "REJEITADA"
    CANCELADA = "CANCELADA"


class TipoProposta(str, enum.Enum):
    NOVO_VERBETE = "NOVO_VERBETE"
    VARIACAO = "VARIACAO"


class Decisao(str, enum.Enum):
    APROVAR = "APROVAR"
    PEDIR_AJUSTES = "PEDIR_AJUSTES"
    REJEITAR = "REJEITAR"


class StatusVideo(str, enum.Enum):
    PROCESSANDO = "PROCESSANDO"
    PRONTO = "PRONTO"
    ERRO = "ERRO"
    REMOVIDO = "REMOVIDO"


# ---------------------------------------------------------------- usuários


class Usuario(Base):
    __tablename__ = "usuario"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(100))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

    papeis_rel: Mapped[list["UsuarioPapel"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin"
    )

    @property
    def papeis(self) -> set[Papel]:
        return {p.papel for p in self.papeis_rel}

    def tem_papel(self, papel: Papel) -> bool:
        return papel in self.papeis


class UsuarioPapel(Base):
    """Um usuário pode ter mais de um papel (RF18)."""

    __tablename__ = "usuario_papel"

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), primary_key=True
    )
    papel: Mapped[Papel] = mapped_column(_enum(Papel), primary_key=True)


# ---------------------------------------------------------------- listas auxiliares (RF13)


class Regiao(Base):
    __tablename__ = "regiao"

    id: Mapped[int] = mapped_column(primary_key=True)
    sigla: Mapped[str] = mapped_column(String(3), unique=True)  # "NAC" ou UF
    nome: Mapped[str] = mapped_column(String(60))


class Assunto(Base):
    __tablename__ = "assunto"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(80), unique=True)


class ClasseGramatical(Base):
    __tablename__ = "classe_gramatical"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(60), unique=True)


class ConfiguracaoMao(Base):
    __tablename__ = "configuracao_mao"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(10), unique=True)
    descricao: Mapped[str] = mapped_column(String(200))  # texto alternativo (WCAG 1.1.1)
    imagem: Mapped[str | None] = mapped_column(String(255))


# ---------------------------------------------------------------- dicionário


class Verbete(Base):
    """Identificado por palavra + acepção (homônimos são verbetes diferentes)."""

    __tablename__ = "verbete"

    id: Mapped[int] = mapped_column(primary_key=True)
    palavra: Mapped[str] = mapped_column(String(120))
    palavra_normalizada: Mapped[str] = mapped_column(String(120), index=True)
    acepcao: Mapped[str] = mapped_column(Text)
    classe_gramatical_id: Mapped[int | None] = mapped_column(ForeignKey("classe_gramatical.id"))
    assunto_id: Mapped[int | None] = mapped_column(ForeignKey("assunto.id"))
    imagem: Mapped[str | None] = mapped_column(String(255))  # ilustra o significado
    imagem_alt: Mapped[str | None] = mapped_column(String(200))
    excluido: Mapped[bool] = mapped_column(Boolean, default=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

    classe_gramatical: Mapped[ClasseGramatical | None] = relationship(lazy="joined")
    assunto: Mapped[Assunto | None] = relationship(lazy="joined")
    sinais: Mapped[list["Sinal"]] = relationship(
        back_populates="verbete", order_by="Sinal.id", lazy="selectin"
    )
    historico: Mapped[list["RegistroHistorico"]] = relationship(
        back_populates="verbete", order_by="RegistroHistorico.data.desc()"
    )

    def definir_palavra(self, palavra: str) -> None:
        self.palavra = palavra.strip().upper()
        self.palavra_normalizada = normalizar(palavra)

    @property
    def sinais_ativos(self) -> list["Sinal"]:
        return [s for s in self.sinais if not s.excluido]


class Sinal(Base):
    """Uma forma de sinalizar o verbete. Várias variantes podem ter a mesma região."""

    __tablename__ = "sinal"

    id: Mapped[int] = mapped_column(primary_key=True)
    verbete_id: Mapped[int] = mapped_column(ForeignKey("verbete.id"), index=True)
    regiao_id: Mapped[int] = mapped_column(ForeignKey("regiao.id"))
    padrao: Mapped[bool] = mapped_column(Boolean, default=False)
    configuracao_mao_id: Mapped[int | None] = mapped_column(ForeignKey("configuracao_mao.id"))
    exemplo: Mapped[str | None] = mapped_column(Text)
    exemplo_libras: Mapped[str | None] = mapped_column(Text)
    descricao: Mapped[str | None] = mapped_column(Text)  # alternativa textual (WCAG 1.2.1)
    video_id: Mapped[int | None] = mapped_column(ForeignKey("video.id"))
    excluido: Mapped[bool] = mapped_column(Boolean, default=False)

    verbete: Mapped[Verbete] = relationship(back_populates="sinais")
    regiao: Mapped[Regiao] = relationship(lazy="joined")
    configuracao_mao: Mapped[ConfiguracaoMao | None] = relationship(lazy="joined")
    video: Mapped["Video | None"] = relationship(lazy="joined")


class Video(Base):
    __tablename__ = "video"

    id: Mapped[int] = mapped_column(primary_key=True)
    arquivo_original: Mapped[str | None] = mapped_column(String(255))
    arquivo: Mapped[str | None] = mapped_column(String(255))  # MP4 convertido
    formato: Mapped[str] = mapped_column(String(10))
    tamanho_mb: Mapped[float] = mapped_column(Float)
    status: Mapped[StatusVideo] = mapped_column(_enum(StatusVideo), default=StatusVideo.PROCESSANDO)
    erro: Mapped[str | None] = mapped_column(Text)
    data_envio: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
    descarte_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    consentimento: Mapped["Consentimento"] = relationship(
        back_populates="video", uselist=False, lazy="joined"
    )


class Consentimento(Base):
    """Consentimento de uso de imagem do titular (quem aparece no vídeo)."""

    __tablename__ = "consentimento"

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int] = mapped_column(ForeignKey("video.id"), unique=True)
    nome_titular: Mapped[str] = mapped_column(String(120))
    maior_de_idade: Mapped[bool] = mapped_column(Boolean)
    nome_responsavel: Mapped[str | None] = mapped_column(String(120))
    aceite_responsavel: Mapped[bool] = mapped_column(Boolean, default=False)
    versao_termo: Mapped[str] = mapped_column(String(10))
    data_aceite: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
    aceito_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id", ondelete="SET NULL"))
    revogado: Mapped[bool] = mapped_column(Boolean, default=False)
    data_revogacao: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    video: Mapped[Video] = relationship(back_populates="consentimento")


# ---------------------------------------------------------------- propostas


class Proposta(Base):
    __tablename__ = "proposta"

    id: Mapped[int] = mapped_column(primary_key=True)
    tipo: Mapped[TipoProposta] = mapped_column(_enum(TipoProposta))
    status: Mapped[StatusProposta] = mapped_column(
        _enum(StatusProposta), default=StatusProposta.RASCUNHO, index=True
    )
    # 0..1: a conta do autor pode ser excluída (LGPD).
    autor_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id", ondelete="SET NULL"))
    verbete_existente_id: Mapped[int | None] = mapped_column(ForeignKey("verbete.id"))

    palavra: Mapped[str | None] = mapped_column(String(120))
    acepcao: Mapped[str | None] = mapped_column(Text)
    classe_gramatical_id: Mapped[int | None] = mapped_column(ForeignKey("classe_gramatical.id"))
    assunto_id: Mapped[int | None] = mapped_column(ForeignKey("assunto.id"))
    regiao_id: Mapped[int | None] = mapped_column(ForeignKey("regiao.id"))
    configuracao_mao_id: Mapped[int | None] = mapped_column(ForeignKey("configuracao_mao.id"))
    exemplo: Mapped[str | None] = mapped_column(Text)
    exemplo_libras: Mapped[str | None] = mapped_column(Text)
    descricao: Mapped[str | None] = mapped_column(Text)
    imagem: Mapped[str | None] = mapped_column(String(255))
    imagem_alt: Mapped[str | None] = mapped_column(String(200))
    # 0..1: o vídeo de uma proposta rejeitada é descartado.
    video_id: Mapped[int | None] = mapped_column(ForeignKey("video.id"))
    sinal_publicado_id: Mapped[int | None] = mapped_column(ForeignKey("sinal.id"))

    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
    enviado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=agora, onupdate=agora
    )

    autor: Mapped[Usuario | None] = relationship(lazy="joined")
    verbete_existente: Mapped[Verbete | None] = relationship(lazy="joined")
    classe_gramatical: Mapped[ClasseGramatical | None] = relationship(lazy="joined")
    assunto: Mapped[Assunto | None] = relationship(lazy="joined")
    regiao: Mapped[Regiao | None] = relationship(lazy="joined")
    configuracao_mao: Mapped[ConfiguracaoMao | None] = relationship(lazy="joined")
    video: Mapped[Video | None] = relationship(lazy="joined")
    avaliacoes: Mapped[list["Avaliacao"]] = relationship(
        back_populates="proposta", order_by="Avaliacao.data", lazy="selectin"
    )


class Avaliacao(Base):
    """Cada decisão do curador fica registrada (vários ciclos de ajuste)."""

    __tablename__ = "avaliacao"

    id: Mapped[int] = mapped_column(primary_key=True)
    proposta_id: Mapped[int] = mapped_column(ForeignKey("proposta.id"), index=True)
    curador_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id", ondelete="SET NULL"))
    decisao: Mapped[Decisao] = mapped_column(_enum(Decisao))
    comentario: Mapped[str | None] = mapped_column(Text)
    data: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

    proposta: Mapped[Proposta] = relationship(back_populates="avaliacoes")
    curador: Mapped[Usuario | None] = relationship(lazy="joined")


# ---------------------------------------------------------------- histórico e notificações


class RegistroHistorico(Base):
    __tablename__ = "registro_historico"

    id: Mapped[int] = mapped_column(primary_key=True)
    verbete_id: Mapped[int] = mapped_column(ForeignKey("verbete.id"), index=True)
    autor_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id", ondelete="SET NULL"))
    data: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
    acao: Mapped[str] = mapped_column(String(40))
    descricao: Mapped[str] = mapped_column(Text)

    verbete: Mapped[Verbete] = relationship(back_populates="historico")
    autor: Mapped[Usuario | None] = relationship(lazy="joined")


class Notificacao(Base):
    __tablename__ = "notificacao"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id", ondelete="CASCADE"), index=True)
    mensagem: Mapped[str] = mapped_column(Text)
    link: Mapped[str | None] = mapped_column(String(255))
    lida: Mapped[bool] = mapped_column(Boolean, default=False)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

