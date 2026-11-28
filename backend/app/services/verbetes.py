"""Consulta (RF01, RF02) e manutenção dos verbetes pelo curador (RF03, RF04, RF09)."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..erros import ErroDominio, NaoEncontrado
from ..models import Sinal, Usuario, Verbete, normalizar
from ..schemas import SinalEdicao, VerbeteEdicao
from . import historico, midia

CAMPOS_BUSCA = ("palavra", "acepcao", "exemplo")


def buscar(
    db: Session,
    *,
    q: str | None = None,
    campo: str = "palavra",
    letra: str | None = None,
    assunto_id: int | None = None,
    configuracao_mao_id: int | None = None,
    regiao_id: int | None = None,
    limite: int = 30,
    deslocamento: int = 0,
) -> tuple[int, list[Verbete]]:
    sinal_ativo = (Sinal.verbete_id == Verbete.id) & Sinal.excluido.is_(False)
    filtros = [Verbete.excluido.is_(False), select(Sinal.id).where(sinal_ativo).exists()]

    if q and q.strip():
        termo = q.strip()
        if campo == "acepcao":
            filtros.append(Verbete.acepcao.ilike(f"%{termo}%"))
        elif campo == "exemplo":
            filtros.append(
                select(Sinal.id)
                .where(sinal_ativo, or_(Sinal.exemplo.ilike(f"%{termo}%"), Sinal.exemplo_libras.ilike(f"%{termo}%")))
                .exists()
            )
        else:
            filtros.append(Verbete.palavra_normalizada.contains(normalizar(termo), autoescape=True))
    if letra:
        filtros.append(Verbete.palavra_normalizada.startswith(normalizar(letra)[:1], autoescape=True))
    if assunto_id is not None:
        filtros.append(Verbete.assunto_id == assunto_id)
    if configuracao_mao_id is not None:
        filtros.append(select(Sinal.id).where(sinal_ativo, Sinal.configuracao_mao_id == configuracao_mao_id).exists())
    if regiao_id is not None:
        filtros.append(select(Sinal.id).where(sinal_ativo, Sinal.regiao_id == regiao_id).exists())

    total = db.scalar(select(func.count()).select_from(Verbete).where(*filtros)) or 0
    ordem = [Verbete.palavra_normalizada, Verbete.id]
    if q and q.strip() and campo == "palavra":
        # Quem começa com o termo vem primeiro ("pai" antes de "país" e de "compaixão").
        comeca = Verbete.palavra_normalizada.startswith(normalizar(q), autoescape=True)
        ordem.insert(0, comeca.desc())
    itens = db.scalars(
        select(Verbete).where(*filtros).order_by(*ordem).limit(limite).offset(deslocamento)
    ).unique().all()
    return total, list(itens)


def obter_publicado(db: Session, verbete_id: int) -> Verbete:
    verbete = db.get(Verbete, verbete_id)
    if verbete is None or verbete.excluido or not verbete.sinais_ativos:
        raise NaoEncontrado("Verbete não encontrado.")
    return verbete


def _obter_sinal(db: Session, sinal_id: int) -> Sinal:
    sinal = db.get(Sinal, sinal_id)
    if sinal is None or sinal.excluido or sinal.verbete.excluido:
        raise NaoEncontrado("Sinal não encontrado.")
    return sinal


def _foto_verbete(v: Verbete) -> dict:
    return {
        "palavra": v.palavra,
        "acepção": v.acepcao,
        "classe gramatical": v.classe_gramatical.nome if v.classe_gramatical else None,
        "assunto": v.assunto.nome if v.assunto else None,
        "texto alternativo da imagem": v.imagem_alt,
    }


def editar_verbete(db: Session, verbete: Verbete, dados: VerbeteEdicao, curador: Usuario) -> Verbete:
    antes = _foto_verbete(verbete)
    valores = dados.model_dump(exclude_unset=True)
    if "palavra" in valores and valores["palavra"]:
        verbete.definir_palavra(valores.pop("palavra"))
    valores.pop("palavra", None)
    for nome, valor in valores.items():
        if nome == "acepcao" and not valor:
            raise ErroDominio("A acepção não pode ficar vazia.")
        setattr(verbete, nome, valor)
    db.flush()
    db.refresh(verbete)
    historico.registrar(db, verbete, curador, "VERBETE_EDITADO", historico.descrever_mudancas(antes, _foto_verbete(verbete)))
    db.commit()
    return verbete


async def trocar_imagem(db: Session, verbete: Verbete, arquivo, curador: Usuario) -> Verbete:
    caminho = await midia.salvar_imagem(arquivo)
    midia.apagar_imagem(verbete.imagem)
    verbete.imagem = caminho
    historico.registrar(db, verbete, curador, "IMAGEM_ALTERADA", "Imagem do verbete substituída")
    db.commit()
    return verbete


def excluir_verbete(db: Session, verbete: Verbete, curador: Usuario) -> None:
    """Exclusão lógica: o verbete sai do dicionário, mas o histórico continua."""
    verbete.excluido = True
    for sinal in verbete.sinais_ativos:
        sinal.excluido = True
    historico.registrar(db, verbete, curador, "VERBETE_EXCLUIDO", f"Verbete \"{verbete.palavra}\" excluído")
    db.commit()


def _foto_sinal(s: Sinal) -> dict:
    return {
        "região": s.regiao.sigla if s.regiao else None,
        "configuração de mão": s.configuracao_mao.codigo if s.configuracao_mao else None,
        "exemplo": s.exemplo,
        "exemplo em Libras": s.exemplo_libras,
        "descrição": s.descricao,
    }


def editar_sinal(db: Session, sinal_id: int, dados: SinalEdicao, curador: Usuario) -> Sinal:
    sinal = _obter_sinal(db, sinal_id)
    antes = _foto_sinal(sinal)
    valores = dados.model_dump(exclude_unset=True)
    if "regiao_id" in valores and valores["regiao_id"] is None:
        raise ErroDominio("O sinal precisa de uma região.")
    for nome, valor in valores.items():
        setattr(sinal, nome, valor)
    db.flush()
    db.refresh(sinal)
    historico.registrar(
        db, sinal.verbete, curador, "SINAL_EDITADO",
        f"Sinal #{sinal.id}: " + historico.descrever_mudancas(antes, _foto_sinal(sinal)),
    )
    db.commit()
    return sinal


def definir_padrao(db: Session, sinal_id: int, curador: Usuario) -> Sinal:
    sinal = _obter_sinal(db, sinal_id)
    for outro in sinal.verbete.sinais_ativos:
        outro.padrao = outro.id == sinal.id
    historico.registrar(db, sinal.verbete, curador, "PADRAO_DEFINIDO", f"Sinal #{sinal.id} marcado como padrão")
    db.commit()
    return sinal


def excluir_sinal(db: Session, sinal_id: int, curador: Usuario) -> Verbete:
    """Excluir o último sinal exclui o verbete (Verbete tem 1..* sinais)."""
    sinal = _obter_sinal(db, sinal_id)
    verbete = sinal.verbete
    sinal.excluido = True
    restantes = [s for s in verbete.sinais_ativos if s.id != sinal.id]
    if sinal.padrao and restantes:
        sinal.padrao = False
        restantes[0].padrao = True
    historico.registrar(db, verbete, curador, "SINAL_EXCLUIDO", f"Sinal #{sinal.id} ({sinal.regiao.sigla}) excluído")
    if not restantes:
        verbete.excluido = True
        historico.registrar(db, verbete, curador, "VERBETE_EXCLUIDO", "Verbete excluído junto com o último sinal")
    db.commit()
    return verbete
