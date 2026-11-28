class ErroDominio(Exception):
    """Regra de negócio violada. Vira uma resposta HTTP com a mensagem em português."""

    status_code = 400

    def __init__(self, mensagem: str, status_code: int | None = None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        if status_code is not None:
            self.status_code = status_code


class NaoEncontrado(ErroDominio):
    status_code = 404


class SemPermissao(ErroDominio):
    status_code = 403


class Conflito(ErroDominio):
    status_code = 409
