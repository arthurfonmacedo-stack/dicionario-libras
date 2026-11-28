from fastapi import APIRouter
from sqlalchemy import select, update

from ..deps import DB, UsuarioAtual
from ..erros import NaoEncontrado
from ..models import Notificacao
from ..schemas import NotificacaoOut

router = APIRouter(prefix="/notificacoes", tags=["notificações"])


@router.get("", response_model=list[NotificacaoOut])
def listar(db: DB, usuario: UsuarioAtual):
    return db.scalars(
        select(Notificacao)
        .where(Notificacao.usuario_id == usuario.id)
        .order_by(Notificacao.criada_em.desc(), Notificacao.id.desc())
        .limit(50)
    ).all()


@router.post("/{notificacao_id}/lida", response_model=NotificacaoOut)
def marcar_lida(notificacao_id: int, db: DB, usuario: UsuarioAtual):
    notificacao = db.get(Notificacao, notificacao_id)
    if notificacao is None or notificacao.usuario_id != usuario.id:
        raise NaoEncontrado("Notificação não encontrada.")
    notificacao.lida = True
    db.commit()
    return notificacao


@router.post("/lidas", status_code=204)
def marcar_todas(db: DB, usuario: UsuarioAtual):
    db.execute(update(Notificacao).where(Notificacao.usuario_id == usuario.id).values(lida=True))
    db.commit()
