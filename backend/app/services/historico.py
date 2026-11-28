"""Histórico de alterações de cada verbete (RF09): quem, quando e o quê."""

from sqlalchemy.orm import Session

from ..models import RegistroHistorico, Usuario, Verbete


def registrar(
    db: Session, verbete: Verbete, autor: Usuario | None, acao: str, descricao: str
) -> None:
    db.add(
        RegistroHistorico(
            verbete=verbete,
            autor_id=autor.id if autor else None,
            acao=acao,
            descricao=descricao,
        )
    )


def descrever_mudancas(antes: dict, depois: dict) -> str:
    partes = [
        f"{campo}: \"{antes.get(campo) or '—'}\" → \"{valor or '—'}\""
        for campo, valor in depois.items()
        if antes.get(campo) != valor
    ]
    return "; ".join(partes) or "Nenhuma mudança"
