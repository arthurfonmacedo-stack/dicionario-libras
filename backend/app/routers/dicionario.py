from typing import Literal

from fastapi import APIRouter, File, Query, UploadFile
from sqlalchemy import select

from .. import serializacao
from ..deps import DB, Curador
from ..models import Assunto, ClasseGramatical, ConfiguracaoMao, Regiao, RegistroHistorico, Verbete, normalizar
from ..erros import NaoEncontrado
from ..schemas import (
    BuscaOut,
    CatalogoOut,
    ConfiguracaoMaoOut,
    HistoricoOut,
    ItemLista,
    RegiaoOut,
    SinalEdicao,
    SinalOut,
    VerbeteEdicao,
    VerbeteOut,
    VerbeteResumo,
    url_midia,
)
from ..services import propostas as svc_propostas
from ..services import verbetes as svc

router = APIRouter(tags=["dicionário"])


@router.get("/catalogo", response_model=CatalogoOut)
def catalogo(db: DB):
    """Listas auxiliares (RF13) usadas nos filtros e formulários."""
    # Ordena em Python para tratar acentos igual em qualquer banco ("Paraíba" antes de "Paraná").
    regioes = sorted(db.scalars(select(Regiao)), key=lambda r: (r.sigla != "NAC", normalizar(r.nome)))
    return CatalogoOut(
        regioes=[RegiaoOut.model_validate(r) for r in regioes],
        assuntos=[ItemLista.model_validate(a) for a in db.scalars(select(Assunto).order_by(Assunto.nome))],
        classes_gramaticais=[
            ItemLista.model_validate(c) for c in db.scalars(select(ClasseGramatical).order_by(ClasseGramatical.nome))
        ],
        configuracoes_mao=[
            ConfiguracaoMaoOut(id=m.id, codigo=m.codigo, descricao=m.descricao, imagem=url_midia(m.imagem))
            for m in db.scalars(select(ConfiguracaoMao).order_by(ConfiguracaoMao.codigo))
        ],
    )


@router.get("/verbetes", response_model=BuscaOut)
def buscar(
    db: DB,
    q: str | None = Query(None, max_length=120),
    campo: Literal["palavra", "acepcao", "exemplo"] = "palavra",
    letra: str | None = Query(None, min_length=1, max_length=1),
    assunto_id: int | None = None,
    configuracao_mao_id: int | None = None,
    regiao_id: int | None = None,
    limite: int = Query(30, ge=1, le=100),
    deslocamento: int = Query(0, ge=0),
):
    """RF01: pesquisa por palavra, letra, assunto e configuração de mão."""
    total, itens = svc.buscar(
        db, q=q, campo=campo, letra=letra, assunto_id=assunto_id,
        configuracao_mao_id=configuracao_mao_id, regiao_id=regiao_id,
        limite=limite, deslocamento=deslocamento,
    )
    return BuscaOut(total=total, itens=[serializacao.resumo(v) for v in itens])


@router.get("/verbetes/mesma-palavra", response_model=list[VerbeteResumo])
def mesma_palavra(db: DB, palavra: str = Query(min_length=1, max_length=120)):
    """Extensão 3a: avisa o colaborador que a palavra já existe."""
    return [serializacao.resumo(v) for v in svc_propostas.mesma_palavra(db, palavra) if v.sinais_ativos]


@router.get("/verbetes/{verbete_id}", response_model=VerbeteOut)
def detalhar(verbete_id: int, db: DB):
    """RF02: verbete com todos os campos e todas as variações."""
    return serializacao.verbete(svc.obter_publicado(db, verbete_id))


# ---------------------------------------------------------------- curador (RF03, RF04, RF09)


@router.patch("/verbetes/{verbete_id}", response_model=VerbeteOut)
def editar(verbete_id: int, dados: VerbeteEdicao, db: DB, curador: Curador):
    verbete = svc.obter_publicado(db, verbete_id)
    return serializacao.verbete(svc.editar_verbete(db, verbete, dados, curador))


@router.put("/verbetes/{verbete_id}/imagem", response_model=VerbeteOut)
async def trocar_imagem(verbete_id: int, db: DB, curador: Curador, arquivo: UploadFile = File(...)):
    verbete = svc.obter_publicado(db, verbete_id)
    return serializacao.verbete(await svc.trocar_imagem(db, verbete, arquivo, curador))


@router.delete("/verbetes/{verbete_id}", status_code=204)
def excluir(verbete_id: int, db: DB, curador: Curador):
    svc.excluir_verbete(db, svc.obter_publicado(db, verbete_id), curador)


@router.get("/verbetes/{verbete_id}/historico", response_model=list[HistoricoOut])
def historico(verbete_id: int, db: DB, _: Curador):
    if db.get(Verbete, verbete_id) is None:
        raise NaoEncontrado("Verbete não encontrado.")
    registros = db.scalars(
        select(RegistroHistorico)
        .where(RegistroHistorico.verbete_id == verbete_id)
        .order_by(RegistroHistorico.data.desc(), RegistroHistorico.id.desc())
    )
    return [serializacao.historico(r) for r in registros]


@router.patch("/sinais/{sinal_id}", response_model=SinalOut)
def editar_sinal(sinal_id: int, dados: SinalEdicao, db: DB, curador: Curador):
    return serializacao.sinal(svc.editar_sinal(db, sinal_id, dados, curador))


@router.post("/sinais/{sinal_id}/padrao", response_model=SinalOut)
def definir_padrao(sinal_id: int, db: DB, curador: Curador):
    return serializacao.sinal(svc.definir_padrao(db, sinal_id, curador))


@router.delete("/sinais/{sinal_id}", status_code=204)
def excluir_sinal(sinal_id: int, db: DB, curador: Curador):
    svc.excluir_sinal(db, sinal_id, curador)
