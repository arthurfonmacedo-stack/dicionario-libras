from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .db import get_db
from .models import Papel, Usuario
from .security import ler_token

DB = Annotated[Session, Depends(get_db)]
_bearer = HTTPBearer(auto_error=False)


def usuario_opcional(
    db: DB, cred: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]
) -> Usuario | None:
    if cred is None:
        return None
    usuario_id = ler_token(cred.credentials)
    usuario = db.get(Usuario, usuario_id) if usuario_id else None
    if usuario is None or not usuario.ativo:
        return None
    return usuario


def usuario_atual(usuario: Annotated[Usuario | None, Depends(usuario_opcional)]) -> Usuario:
    if usuario is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Faça login para continuar.")
    return usuario


def exige_papel(papel: Papel):
    """RNF05: o papel é sempre checado no servidor."""

    def checar(usuario: Annotated[Usuario, Depends(usuario_atual)]) -> Usuario:
        if not usuario.tem_papel(papel):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Você não tem permissão para isso.")
        return usuario

    return checar


UsuarioAtual = Annotated[Usuario, Depends(usuario_atual)]
Colaborador = Annotated[Usuario, Depends(exige_papel(Papel.COLABORADOR))]
Curador = Annotated[Usuario, Depends(exige_papel(Papel.CURADOR))]
