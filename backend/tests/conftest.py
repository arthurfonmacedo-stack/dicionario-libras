"""Os testes usam SQLite em arquivo temporário; o código é o mesmo que roda no Postgres.

Para rodar contra um Postgres, defina PG_TESTE com a URL de um banco DESCARTÁVEL
(as tabelas são apagadas e recriadas a cada teste).
"""

import os
import subprocess
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="libras-testes-"))
os.environ["DATABASE_URL"] = os.environ.get("PG_TESTE") or f"sqlite:///{(_TMP / 'teste.db').as_posix()}"
os.environ["MEDIA_DIR"] = str(_TMP / "media")

import imageio_ffmpeg  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import popular  # noqa: E402


@pytest.fixture(scope="session")
def video_teste() -> bytes:
    """Gera um vídeo de 1 segundo com o ffmpeg."""
    destino = _TMP / "teste.mp4"
    subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi",
         "-i", "testsrc=duration=1:size=320x240:rate=10", "-pix_fmt", "yuv420p", str(destino)],
        check=True,
    )
    return destino.read_bytes()


@pytest.fixture()
def cliente():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        popular(db)
    with TestClient(app) as c:
        yield c


def entrar(cliente: TestClient, email: str, senha: str) -> dict:
    r = cliente.post("/api/auth/login", json={"email": email, "senha": senha})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture()
def colaboradora(cliente):
    return entrar(cliente, "colaboradora@dicionario.test", "colabora123")


@pytest.fixture()
def curadora(cliente):
    return entrar(cliente, "curadora@dicionario.test", "curadora123")


@pytest.fixture()
def curador(cliente):
    return entrar(cliente, "curador@dicionario.test", "curador123")
