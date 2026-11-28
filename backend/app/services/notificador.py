"""Notificador (RF08). As notificações ficam no app; o e-mail é só simulado no log."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Notificacao, Papel, Proposta, StatusProposta, Usuario, UsuarioPapel

log = logging.getLogger("notificador")

_MENSAGENS = {
    StatusProposta.APROVADA: "Sua proposta \"{palavra}\" foi aprovada e já está no dicionário.",
    StatusProposta.AJUSTES_SOLICITADOS: "O curador pediu ajustes na sua proposta \"{palavra}\".",
    StatusProposta.REJEITADA: "Sua proposta \"{palavra}\" foi rejeitada.",
}


def _palavra(proposta: Proposta) -> str:
    if proposta.verbete_existente is not None:
        return proposta.verbete_existente.palavra
    return proposta.palavra or f"#{proposta.id}"


def _enviar(db: Session, usuario: Usuario, mensagem: str, link: str) -> None:
    db.add(Notificacao(usuario_id=usuario.id, mensagem=mensagem, link=link))
    log.info("[e-mail simulado] para=%s | %s", usuario.email, mensagem)


def notificar_curadores(db: Session, proposta: Proposta) -> None:
    curadores = db.scalars(
        select(Usuario)
        .join(UsuarioPapel)
        .where(UsuarioPapel.papel == Papel.CURADOR, Usuario.ativo.is_(True))
    ).all()
    mensagem = f"Nova proposta para avaliar: \"{_palavra(proposta)}\"."
    for curador in curadores:
        if curador.id != proposta.autor_id:
            _enviar(db, curador, mensagem, f"/curadoria/{proposta.id}")


def notificar_colaborador(db: Session, proposta: Proposta) -> None:
    if proposta.autor is None or proposta.status not in _MENSAGENS:
        return
    mensagem = _MENSAGENS[proposta.status].format(palavra=_palavra(proposta))
    _enviar(db, proposta.autor, mensagem, f"/minhas-propostas/{proposta.id}")
