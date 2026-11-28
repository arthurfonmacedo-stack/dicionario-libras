from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from .. import serializacao
from ..deps import DB, UsuarioAtual
from ..models import Papel, Usuario, UsuarioPapel
from ..schemas import CadastroIn, LoginIn, TokenOut, UsuarioOut
from ..security import conferir_senha, criar_token, gerar_hash

router = APIRouter(prefix="/auth", tags=["autenticação"])


@router.post("/cadastro", response_model=TokenOut, status_code=201)
def cadastrar(dados: CadastroIn, db: DB):
    """Autocadastro: toda conta nova começa como colaborador."""
    email = dados.email.lower()
    if db.scalar(select(Usuario).where(Usuario.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe uma conta com esse e-mail.")
    usuario = Usuario(nome=dados.nome.strip(), email=email, senha_hash=gerar_hash(dados.senha))
    usuario.papeis_rel.append(UsuarioPapel(papel=Papel.COLABORADOR))
    db.add(usuario)
    db.commit()
    return TokenOut(token=criar_token(usuario.id), usuario=serializacao.usuario(usuario))


@router.post("/login", response_model=TokenOut)
def entrar(dados: LoginIn, db: DB):
    usuario = db.scalar(select(Usuario).where(Usuario.email == dados.email.lower()))
    if usuario is None or not usuario.ativo or not conferir_senha(dados.senha, usuario.senha_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "E-mail ou senha incorretos.")
    return TokenOut(token=criar_token(usuario.id), usuario=serializacao.usuario(usuario))


@router.get("/eu", response_model=UsuarioOut)
def eu(usuario: UsuarioAtual):
    return serializacao.usuario(usuario)
