"""Upload, validação, conversão e descarte de vídeos e imagens (RNF06 e política de descarte)."""

import logging
import shutil
import subprocess
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from ..config import settings
from ..erros import ErroDominio
from ..models import StatusVideo, Video

log = logging.getLogger("midia")
_BLOCO = 1024 * 1024


def _ffmpeg() -> str | None:
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # pragma: no cover - depende do ambiente
        return shutil.which("ffmpeg")


def caminho_absoluto(relativo: str) -> Path:
    return settings.media_dir / relativo


async def _gravar_limitado(arquivo: UploadFile, destino: Path, limite_mb: int) -> float:
    destino.parent.mkdir(parents=True, exist_ok=True)
    limite = limite_mb * _BLOCO
    total = 0
    with destino.open("wb") as saida:
        while bloco := await arquivo.read(_BLOCO):
            total += len(bloco)
            if total > limite:
                saida.close()
                destino.unlink(missing_ok=True)
                raise ErroDominio(f"O arquivo passa de {limite_mb} MB. Envie um arquivo menor.", 413)
            saida.write(bloco)
    if total == 0:
        destino.unlink(missing_ok=True)
        raise ErroDominio("O arquivo está vazio.")
    return total / _BLOCO


def _parece_video(caminho: Path, formato: str) -> bool:
    """Confere a assinatura do arquivo, e não só a extensão."""
    with caminho.open("rb") as f:
        cabecalho = f.read(16)
    if formato in ("mp4", "mov"):
        return cabecalho[4:8] == b"ftyp"
    if formato in ("webm", "mkv"):
        return cabecalho[:4] == b"\x1a\x45\xdf\xa3"
    if formato == "avi":
        return cabecalho[:4] == b"RIFF" and cabecalho[8:12] == b"AVI "
    return False


async def salvar_video(db: Session, arquivo: UploadFile) -> Video:
    """Passo 7 do caso de uso: valida formato e tamanho. Erros voltam em texto (WCAG 3.3.1)."""
    nome = arquivo.filename or ""
    formato = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    if formato not in settings.video_formatos:
        aceitos = ", ".join(f.upper() for f in settings.video_formatos)
        raise ErroDominio(f"Formato de vídeo não aceito. Use um destes: {aceitos}.", 415)

    relativo = f"videos/originais/{uuid.uuid4().hex}.{formato}"
    destino = caminho_absoluto(relativo)
    tamanho = await _gravar_limitado(arquivo, destino, settings.video_max_mb)
    if not _parece_video(destino, formato):
        destino.unlink(missing_ok=True)
        raise ErroDominio("O arquivo não parece ser um vídeo válido.", 415)

    video = Video(arquivo_original=relativo, formato=formato, tamanho_mb=round(tamanho, 2))
    db.add(video)
    db.flush()
    return video


def converter_video(fabrica: sessionmaker, video_id: int) -> None:
    """Converte para MP4 (H.264, sem áudio, até 720p). Roda em segundo plano após o upload."""
    with fabrica() as db:
        video = db.get(Video, video_id)
        if video is None or video.arquivo_original is None:
            return
        origem = caminho_absoluto(video.arquivo_original)
        relativo = f"videos/{uuid.uuid4().hex}.mp4"
        destino = caminho_absoluto(relativo)
        destino.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg = _ffmpeg()
        try:
            if ffmpeg is None:
                raise RuntimeError("ffmpeg não encontrado no servidor")
            altura = settings.video_altura_max
            resultado = subprocess.run(
                [ffmpeg, "-y", "-loglevel", "error", "-i", str(origem),
                 "-vf", f"scale=-2:'min({altura},ih)'", "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "26", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", str(destino)],
                capture_output=True, text=True, timeout=600,
            )
            if resultado.returncode != 0:
                raise RuntimeError(resultado.stderr.strip()[-500:] or "falha na conversão")
            video.arquivo = relativo
            video.status = StatusVideo.PRONTO
            video.erro = None
            origem.unlink(missing_ok=True)
            video.arquivo_original = None
        except Exception as exc:  # noqa: BLE001 - qualquer falha vira status ERRO
            log.warning("Falha ao converter vídeo %s: %s", video_id, exc)
            destino.unlink(missing_ok=True)
            video.status = StatusVideo.ERRO
            video.erro = "Não foi possível processar o vídeo. Tente outro arquivo."
        db.commit()


def apagar_arquivos(video: Video) -> None:
    for relativo in (video.arquivo, video.arquivo_original):
        if relativo:
            caminho_absoluto(relativo).unlink(missing_ok=True)
    video.arquivo = None
    video.arquivo_original = None
    video.status = StatusVideo.REMOVIDO


def agendar_descarte(video: Video) -> None:
    video.descarte_em = datetime.now(timezone.utc) + timedelta(days=settings.dias_descarte)


def executar_descartes(db: Session) -> int:
    """Apaga os vídeos cujo prazo de descarte venceu. Roda ao iniciar o servidor."""
    vencidos = db.scalars(
        select(Video).where(
            Video.descarte_em.is_not(None),
            Video.descarte_em <= datetime.now(timezone.utc),
            Video.status != StatusVideo.REMOVIDO,
        )
    ).all()
    for video in vencidos:
        apagar_arquivos(video)
    db.commit()
    return len(vencidos)


_IMAGENS = {"jpg": b"\xff\xd8\xff", "jpeg": b"\xff\xd8\xff", "png": b"\x89PNG", "webp": b"RIFF"}


async def salvar_imagem(arquivo: UploadFile) -> str:
    nome = arquivo.filename or ""
    formato = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    if formato not in _IMAGENS:
        raise ErroDominio("Formato de imagem não aceito. Use JPG, PNG ou WEBP.", 415)
    relativo = f"imagens/{uuid.uuid4().hex}.{formato}"
    destino = caminho_absoluto(relativo)
    await _gravar_limitado(arquivo, destino, settings.imagem_max_mb)
    with destino.open("rb") as f:
        if not f.read(4).startswith(_IMAGENS[formato]):
            destino.unlink(missing_ok=True)
            raise ErroDominio("O arquivo não parece ser uma imagem válida.", 415)
    return relativo


def apagar_imagem(relativo: str | None) -> None:
    if relativo:
        caminho_absoluto(relativo).unlink(missing_ok=True)
