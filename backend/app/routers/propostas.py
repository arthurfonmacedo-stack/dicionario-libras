from fastapi import APIRouter, BackgroundTasks, File, Form, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from .. import serializacao
from ..deps import DB, Colaborador, Curador, UsuarioAtual
from ..models import Proposta
from ..schemas import AvaliacaoIn, PropostaCampos, PropostaNova, PropostaOut, TermoOut
from ..config import settings
from ..services import midia
from ..services import propostas as svc

router = APIRouter(prefix="/propostas", tags=["propostas"])


@router.get("/termo", response_model=TermoOut)
def termo():
    """Termo de uso de imagem exibido antes do envio do vídeo (passo 4)."""
    return TermoOut(versao=settings.versao_termo, texto=svc.texto_termo())


# ---------------------------------------------------------------- colaborador


@router.post("", response_model=PropostaOut, status_code=201)
def criar(dados: PropostaNova, db: DB, autor: Colaborador):
    """Passos 1 a 3: cria a proposta como rascunho."""
    return serializacao.proposta(svc.criar(db, autor, dados))


@router.get("/minhas", response_model=list[PropostaOut])
def minhas(db: DB, usuario: UsuarioAtual):
    """RF15: status das próprias propostas."""
    propostas = db.scalars(
        select(Proposta).where(Proposta.autor_id == usuario.id).order_by(Proposta.atualizado_em.desc())
    ).unique()
    return [serializacao.proposta(p) for p in propostas]


@router.patch("/{proposta_id}", response_model=PropostaOut)
def atualizar(proposta_id: int, dados: PropostaCampos, db: DB, usuario: UsuarioAtual):
    proposta = svc.obter_do_autor(db, proposta_id, usuario)
    return serializacao.proposta(svc.atualizar(db, proposta, dados))


@router.post("/{proposta_id}/video", response_model=PropostaOut)
async def enviar_video(
    proposta_id: int,
    db: DB,
    usuario: UsuarioAtual,
    tarefas: BackgroundTasks,
    arquivo: UploadFile = File(...),
    aceite_termo: bool = Form(...),
    nome_titular: str = Form(...),
    maior_de_idade: bool = Form(...),
    nome_responsavel: str | None = Form(None),
    aceite_responsavel: bool = Form(False),
):
    """Passos 4 a 7 (RF05, RF11): termo + consentimento + vídeo numa única requisição."""
    proposta = svc.obter_do_autor(db, proposta_id, usuario)
    video = await svc.anexar_video(
        db, proposta, usuario, arquivo,
        aceite_termo=aceite_termo, nome_titular=nome_titular, maior_de_idade=maior_de_idade,
        nome_responsavel=nome_responsavel, aceite_responsavel=aceite_responsavel,
    )
    tarefas.add_task(midia.converter_video, sessionmaker(bind=db.get_bind(), expire_on_commit=False), video.id)
    return serializacao.proposta(proposta)


@router.post("/{proposta_id}/imagem", response_model=PropostaOut)
async def enviar_imagem(proposta_id: int, db: DB, usuario: UsuarioAtual, arquivo: UploadFile = File(...)):
    proposta = svc.obter_do_autor(db, proposta_id, usuario)
    return serializacao.proposta(await svc.anexar_imagem(db, proposta, arquivo))


@router.post("/{proposta_id}/enviar", response_model=PropostaOut)
def enviar(proposta_id: int, db: DB, usuario: UsuarioAtual):
    """RF06 e RF16: envia (ou reenvia após ajustes) para a fila do curador."""
    proposta = svc.obter_do_autor(db, proposta_id, usuario)
    return serializacao.proposta(svc.enviar(db, proposta))


@router.post("/{proposta_id}/cancelar", response_model=PropostaOut)
def cancelar(proposta_id: int, db: DB, usuario: UsuarioAtual):
    proposta = svc.obter_do_autor(db, proposta_id, usuario)
    return serializacao.proposta(svc.cancelar(db, proposta))


# ---------------------------------------------------------------- curador


@router.get("/pendentes", response_model=list[PropostaOut])
def pendentes(db: DB, _: Curador):
    """RF17: fila de propostas pendentes, da mais antiga para a mais nova."""
    return [serializacao.proposta(p) for p in svc.listar_pendentes(db)]


@router.post("/{proposta_id}/avaliar", response_model=PropostaOut)
def avaliar(proposta_id: int, dados: AvaliacaoIn, db: DB, curador: Curador):
    """RF07: aprovar, pedir ajustes ou rejeitar, com justificativa nos dois últimos casos."""
    proposta = svc.obter(db, proposta_id)
    return serializacao.proposta(svc.avaliar(db, proposta, curador, dados.decisao, dados.comentario))


@router.get("/{proposta_id}", response_model=PropostaOut)
def detalhar(proposta_id: int, db: DB, usuario: UsuarioAtual):
    return serializacao.proposta(svc.obter_visivel(db, proposta_id, usuario))
