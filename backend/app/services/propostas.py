"""Fluxo de proposta e aprovação (caso de uso 2.7 e Quadro 6, com os ajustes de docs/decisoes.md).

Estados:
    RASCUNHO --enviar--> PENDENTE --aprovar--> APROVADA (sinal publicado)
                                  --pedir ajustes--> AJUSTES_SOLICITADOS --enviar--> PENDENTE
                                  --rejeitar--> REJEITADA (vídeo descartado em 30 dias)
    RASCUNHO / AJUSTES_SOLICITADOS --cancelar--> CANCELADA
"""

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..erros import Conflito, ErroDominio, NaoEncontrado, SemPermissao
from ..models import (
    Avaliacao,
    Consentimento,
    Decisao,
    Papel,
    Proposta,
    Sinal,
    StatusProposta,
    StatusVideo,
    TipoProposta,
    Usuario,
    Verbete,
    Video,
    normalizar,
)
from ..schemas import PropostaCampos, PropostaNova
from . import historico, midia, notificador

EDITAVEIS = {StatusProposta.RASCUNHO, StatusProposta.AJUSTES_SOLICITADOS}

TERMO_USO_IMAGEM = (
    "Termo de autorização de uso de imagem (versão {versao}).\n\n"
    "1. O vídeo mostra o rosto e o corpo da pessoa que sinaliza, e por isso é um dado pessoal (LGPD).\n"
    "2. A imagem será usada com uma única finalidade: exibir o sinal no Dicionário de Libras.\n"
    "3. Ao aceitar, você declara ter a autorização da pessoa que aparece no vídeo. Se ela for menor "
    "de 18 anos, é preciso o nome e o aceite do responsável legal.\n"
    "4. O consentimento pode ser revogado a qualquer momento. O vídeo é então retirado do ar e apagado.\n"
    "5. Se a proposta for rejeitada, o vídeo é apagado em até {dias} dias."
)


def texto_termo() -> str:
    return TERMO_USO_IMAGEM.format(versao=settings.versao_termo, dias=settings.dias_descarte)


# ---------------------------------------------------------------- consultas


def obter(db: Session, proposta_id: int) -> Proposta:
    proposta = db.get(Proposta, proposta_id)
    if proposta is None:
        raise NaoEncontrado("Proposta não encontrada.")
    return proposta


def obter_visivel(db: Session, proposta_id: int, usuario: Usuario) -> Proposta:
    proposta = obter(db, proposta_id)
    if proposta.autor_id != usuario.id and not usuario.tem_papel(Papel.CURADOR):
        raise SemPermissao("Você não pode ver esta proposta.")
    return proposta


def obter_do_autor(db: Session, proposta_id: int, usuario: Usuario) -> Proposta:
    proposta = obter(db, proposta_id)
    if proposta.autor_id != usuario.id:
        raise SemPermissao("Só o autor pode alterar esta proposta.")
    return proposta


def pendencias(proposta: Proposta) -> list[str]:
    """O que falta para a proposta poder ser enviada (usado pela API e pela interface)."""
    faltando: list[str] = []
    if proposta.tipo == TipoProposta.NOVO_VERBETE:
        if not proposta.palavra:
            faltando.append("palavra")
        if not proposta.acepcao:
            faltando.append("acepção")
        if proposta.classe_gramatical_id is None:
            faltando.append("classe gramatical")
    elif proposta.verbete_existente_id is None:
        faltando.append("verbete da variação")
    if proposta.regiao_id is None:
        faltando.append("região")
    if proposta.configuracao_mao_id is None:
        faltando.append("configuração de mão")
    if not proposta.descricao:
        faltando.append("descrição do sinal")
    video = proposta.video
    if video is None or video.status == StatusVideo.REMOVIDO:
        faltando.append("vídeo")
    elif video.status == StatusVideo.PROCESSANDO:
        faltando.append("vídeo ainda em processamento")
    elif video.status == StatusVideo.ERRO:
        faltando.append("vídeo com erro: envie outro")
    return faltando


def mesma_palavra(db: Session, palavra: str) -> list[Verbete]:
    """Extensão 3a: verbetes publicados com a mesma palavra (pode ser homônimo ou variação)."""
    return list(
        db.scalars(
            select(Verbete)
            .where(Verbete.palavra_normalizada == normalizar(palavra), Verbete.excluido.is_(False))
            .order_by(Verbete.id)
        )
    )


# ---------------------------------------------------------------- colaborador


def _verbete_publicado(db: Session, verbete_id: int) -> Verbete:
    verbete = db.get(Verbete, verbete_id)
    if verbete is None or verbete.excluido:
        raise NaoEncontrado("Verbete não encontrado.")
    return verbete


def _aplicar_campos(proposta: Proposta, campos: PropostaCampos) -> None:
    for nome, valor in campos.model_dump(exclude_unset=True).items():
        if isinstance(valor, str):
            valor = valor.strip() or None
        setattr(proposta, nome, valor)


def criar(db: Session, autor: Usuario, dados: PropostaNova) -> Proposta:
    proposta = Proposta(tipo=dados.tipo, autor_id=autor.id, status=StatusProposta.RASCUNHO)
    if dados.tipo == TipoProposta.VARIACAO:
        if dados.verbete_existente_id is None:
            raise ErroDominio("Escolha o verbete ao qual a variação pertence.")
        proposta.verbete_existente = _verbete_publicado(db, dados.verbete_existente_id)
    _aplicar_campos(proposta, PropostaCampos(**dados.model_dump(exclude={"tipo", "verbete_existente_id"}, exclude_unset=True)))
    db.add(proposta)
    db.commit()
    return proposta


def _exigir_editavel(proposta: Proposta) -> None:
    if proposta.status not in EDITAVEIS:
        raise ErroDominio("A proposta só pode ser alterada em rascunho ou quando há ajustes pedidos.", 409)


def atualizar(db: Session, proposta: Proposta, campos: PropostaCampos) -> Proposta:
    _exigir_editavel(proposta)
    _aplicar_campos(proposta, campos)
    db.commit()
    return proposta


async def anexar_video(
    db: Session,
    proposta: Proposta,
    autor: Usuario,
    arquivo,
    *,
    aceite_termo: bool,
    nome_titular: str,
    maior_de_idade: bool,
    nome_responsavel: str | None,
    aceite_responsavel: bool,
) -> Video:
    """Passos 4 a 7: o termo é conferido antes de o arquivo ser gravado.

    Vídeo e consentimento são criados juntos, então não sobra consentimento sem vídeo.
    Trocar o vídeo (inclusive num reenvio) exige um novo consentimento.
    """
    _exigir_editavel(proposta)
    if not aceite_termo:
        raise ErroDominio("É preciso aceitar o termo de uso de imagem antes de enviar o vídeo.")
    nome_titular = (nome_titular or "").strip()
    if not nome_titular:
        raise ErroDominio("Informe o nome da pessoa que aparece no vídeo.")
    nome_responsavel = (nome_responsavel or "").strip() or None
    if not maior_de_idade and (not nome_responsavel or not aceite_responsavel):
        raise ErroDominio(
            "A pessoa do vídeo é menor de idade: informe o nome do responsável legal e o aceite dele."
        )

    video = await midia.salvar_video(db, arquivo)
    db.add(
        Consentimento(
            video=video,
            nome_titular=nome_titular,
            maior_de_idade=maior_de_idade,
            nome_responsavel=None if maior_de_idade else nome_responsavel,
            aceite_responsavel=False if maior_de_idade else aceite_responsavel,
            versao_termo=settings.versao_termo,
            aceito_por_id=autor.id,
        )
    )
    anterior = proposta.video
    proposta.video = video
    if anterior is not None:
        midia.apagar_arquivos(anterior)  # nunca foi publicado, pode sair na hora
    db.commit()
    return video


async def anexar_imagem(db: Session, proposta: Proposta, arquivo) -> Proposta:
    _exigir_editavel(proposta)
    if proposta.tipo != TipoProposta.NOVO_VERBETE:
        raise ErroDominio("A imagem pertence ao verbete. Numa variação, use a do verbete existente.")
    caminho = await midia.salvar_imagem(arquivo)
    midia.apagar_imagem(proposta.imagem)
    proposta.imagem = caminho
    db.commit()
    return proposta


def enviar(db: Session, proposta: Proposta) -> Proposta:
    """Passo 8 (envio inicial) e reenvio após ajustes (RF16)."""
    _exigir_editavel(proposta)
    faltando = pendencias(proposta)
    if faltando:
        raise ErroDominio("Falta preencher: " + ", ".join(faltando) + ".", 422)
    proposta.status = StatusProposta.PENDENTE
    proposta.enviado_em = datetime.now(timezone.utc)
    notificador.notificar_curadores(db, proposta)
    db.commit()
    return proposta


def cancelar(db: Session, proposta: Proposta) -> Proposta:
    _exigir_editavel(proposta)
    proposta.status = StatusProposta.CANCELADA
    if proposta.video is not None:
        midia.apagar_arquivos(proposta.video)
    midia.apagar_imagem(proposta.imagem)
    proposta.imagem = None
    db.commit()
    return proposta


# ---------------------------------------------------------------- curador


def listar_pendentes(db: Session) -> list[Proposta]:
    return list(
        db.scalars(
            select(Proposta)
            .where(Proposta.status == StatusProposta.PENDENTE)
            .order_by(Proposta.enviado_em)
        ).unique()
    )


def _publicar(db: Session, proposta: Proposta, curador: Usuario) -> Sinal:
    if proposta.tipo == TipoProposta.NOVO_VERBETE:
        palavra = normalizar(proposta.palavra or "")
        acepcao = normalizar(proposta.acepcao or "")
        for existente in mesma_palavra(db, palavra):
            if normalizar(existente.acepcao) == acepcao:
                raise Conflito(
                    "Já existe um verbete com essa palavra e acepção. Peça ao colaborador para "
                    "enviar como variação."
                )
        verbete = Verbete(
            acepcao=proposta.acepcao,
            classe_gramatical_id=proposta.classe_gramatical_id,
            assunto_id=proposta.assunto_id,
            imagem=proposta.imagem,
            imagem_alt=proposta.imagem_alt,
        )
        verbete.definir_palavra(proposta.palavra or "")
        db.add(verbete)
        acao, texto = "VERBETE_CRIADO", "Verbete criado"
    else:
        verbete = _verbete_publicado(db, proposta.verbete_existente_id or 0)
        acao, texto = "VARIACAO_ADICIONADA", "Variação adicionada"

    sinal = Sinal(
        verbete=verbete,
        regiao_id=proposta.regiao_id,
        padrao=not verbete.sinais_ativos,  # o primeiro sinal do verbete é o padrão
        configuracao_mao_id=proposta.configuracao_mao_id,
        exemplo=proposta.exemplo,
        exemplo_libras=proposta.exemplo_libras,
        descricao=proposta.descricao,
        video_id=proposta.video_id,
    )
    db.add(sinal)
    db.flush()
    autor = proposta.autor.nome if proposta.autor else "autor removido"
    historico.registrar(
        db, verbete, curador, acao,
        f"{texto} a partir da proposta #{proposta.id} de {autor}, aprovada por {curador.nome}.",
    )
    return sinal


def avaliar(
    db: Session, proposta: Proposta, curador: Usuario, decisao: Decisao, comentario: str | None
) -> Proposta:
    """Passos 9 a 12 e extensões 11a e 11b (RF07)."""
    if proposta.status != StatusProposta.PENDENTE:
        raise ErroDominio("Só propostas pendentes podem ser avaliadas.", 409)
    if proposta.autor_id == curador.id:
        raise SemPermissao("Você não pode avaliar a sua própria proposta.")
    comentario = (comentario or "").strip() or None
    if decisao != Decisao.APROVAR and not comentario:
        raise ErroDominio("A justificativa é obrigatória para rejeitar ou pedir ajustes.", 422)

    if decisao == Decisao.APROVAR:
        if proposta.video is None or proposta.video.status != StatusVideo.PRONTO:
            raise ErroDominio("O vídeo da proposta não está pronto.", 409)
        sinal = _publicar(db, proposta, curador)
        proposta.sinal_publicado_id = sinal.id
        proposta.status = StatusProposta.APROVADA
    elif decisao == Decisao.PEDIR_AJUSTES:
        proposta.status = StatusProposta.AJUSTES_SOLICITADOS
    else:
        proposta.status = StatusProposta.REJEITADA
        if proposta.video is not None:
            midia.agendar_descarte(proposta.video)

    db.add(Avaliacao(proposta=proposta, curador_id=curador.id, decisao=decisao, comentario=comentario))
    notificador.notificar_colaborador(db, proposta)
    db.commit()
    return proposta


def contar_pendentes(db: Session) -> int:
    return db.scalar(
        select(func.count()).select_from(Proposta).where(Proposta.status == StatusProposta.PENDENTE)
    ) or 0
