"""Converte entidades em respostas da API."""

from sqlalchemy.orm import object_session

from .models import Proposta, RegistroHistorico, Sinal, StatusVideo, Usuario, Verbete, Video
from .schemas import (
    AvaliacaoOut,
    ConfiguracaoMaoOut,
    ConsentimentoOut,
    HistoricoOut,
    ItemLista,
    PropostaOut,
    RegiaoOut,
    SinalOut,
    UsuarioOut,
    VerbeteOut,
    VerbeteResumo,
    VideoOut,
    url_midia,
)
from .services.propostas import pendencias


def usuario(u: Usuario) -> UsuarioOut:
    return UsuarioOut(id=u.id, nome=u.nome, email=u.email, papeis=sorted(u.papeis))


def video(v: Video | None, publico: bool = False) -> VideoOut | None:
    if v is None:
        return None
    revogado = v.consentimento is not None and v.consentimento.revogado
    if publico and (v.status != StatusVideo.PRONTO or revogado):
        return None
    url = url_midia(v.arquivo) if v.status == StatusVideo.PRONTO and not revogado else None
    return VideoOut(id=v.id, status=v.status, url=url, erro=v.erro)


def _item(obj) -> ItemLista | None:
    return ItemLista(id=obj.id, nome=obj.nome) if obj is not None else None


def _mao(obj) -> ConfiguracaoMaoOut | None:
    if obj is None:
        return None
    return ConfiguracaoMaoOut(id=obj.id, codigo=obj.codigo, descricao=obj.descricao, imagem=url_midia(obj.imagem))


def sinal(s: Sinal) -> SinalOut:
    return SinalOut(
        id=s.id,
        regiao=RegiaoOut.model_validate(s.regiao),
        padrao=s.padrao,
        configuracao_mao=_mao(s.configuracao_mao),
        exemplo=s.exemplo,
        exemplo_libras=s.exemplo_libras,
        descricao=s.descricao,
        video=video(s.video, publico=True),
    )


def verbete(v: Verbete) -> VerbeteOut:
    sinais = sorted(v.sinais_ativos, key=lambda s: (not s.padrao, s.regiao.sigla != "NAC", s.regiao.sigla, s.id))
    return VerbeteOut(
        id=v.id,
        palavra=v.palavra,
        acepcao=v.acepcao,
        assunto=_item(v.assunto),
        classe_gramatical=_item(v.classe_gramatical),
        imagem=url_midia(v.imagem),
        imagem_alt=v.imagem_alt,
        sinais=[sinal(s) for s in sinais],
    )


def resumo(v: Verbete) -> VerbeteResumo:
    ativos = v.sinais_ativos
    return VerbeteResumo(
        id=v.id,
        palavra=v.palavra,
        acepcao=v.acepcao,
        assunto=v.assunto.nome if v.assunto else None,
        classe_gramatical=v.classe_gramatical.nome if v.classe_gramatical else None,
        total_sinais=len(ativos),
        regioes=sorted({s.regiao.sigla for s in ativos}),
    )


def historico(r: RegistroHistorico) -> HistoricoOut:
    return HistoricoOut(id=r.id, data=r.data, acao=r.acao, descricao=r.descricao, autor=r.autor.nome if r.autor else None)


def proposta(p: Proposta) -> PropostaOut:
    c = p.video.consentimento if p.video is not None else None
    sinal_verbete = None
    if p.sinal_publicado_id is not None:
        s = object_session(p).get(Sinal, p.sinal_publicado_id)
        sinal_verbete = s.verbete_id if s else None
    return PropostaOut(
        id=p.id,
        tipo=p.tipo,
        status=p.status,
        autor=p.autor.nome if p.autor else None,
        autor_id=p.autor_id,
        verbete_existente=resumo(p.verbete_existente) if p.verbete_existente else None,
        palavra=p.palavra,
        acepcao=p.acepcao,
        classe_gramatical=_item(p.classe_gramatical),
        assunto=_item(p.assunto),
        regiao=RegiaoOut.model_validate(p.regiao) if p.regiao else None,
        configuracao_mao=_mao(p.configuracao_mao),
        exemplo=p.exemplo,
        exemplo_libras=p.exemplo_libras,
        descricao=p.descricao,
        imagem=url_midia(p.imagem),
        imagem_alt=p.imagem_alt,
        video=video(p.video),
        consentimento=ConsentimentoOut(
            nome_titular=c.nome_titular,
            maior_de_idade=c.maior_de_idade,
            nome_responsavel=c.nome_responsavel,
            versao_termo=c.versao_termo,
            data_aceite=c.data_aceite,
            revogado=c.revogado,
        ) if c is not None else None,
        avaliacoes=[
            AvaliacaoOut(id=a.id, decisao=a.decisao, comentario=a.comentario, data=a.data,
                         curador=a.curador.nome if a.curador else None)
            for a in p.avaliacoes
        ],
        sinal_publicado_verbete_id=sinal_verbete,
        criado_em=p.criado_em,
        enviado_em=p.enviado_em,
        atualizado_em=p.atualizado_em,
        pendencias=pendencias(p),
    )
