from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    # Postgres local na porta 5433 (a 5432 já é usada por outro banco no notebook).
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/dicionario_libras"
    secret_key: str = "troque-esta-chave-em-producao"
    token_horas: int = 12
    media_dir: Path = BASE_DIR / "media"
    cors_origins: list[str] = ["http://localhost:5173"]

    # RNF06: no máximo 50 MB no envio, convertido para MP4 até 720p.
    video_max_mb: int = 50
    video_altura_max: int = 720
    video_formatos: list[str] = ["mp4", "webm", "mov", "mkv", "avi"]
    imagem_max_mb: int = 5

    # Política de descarte: vídeo de proposta rejeitada apagado em até 30 dias.
    dias_descarte: int = 30
    versao_termo: str = "1.0"


settings = Settings()
