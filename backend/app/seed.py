"""Cria as tabelas e insere dados de exemplo.

Uso:
    python -m app.seed            # cria tabelas e insere o seed (se o banco estiver vazio)
    python -m app.seed --recriar  # APAGA todas as tabelas e recria do zero
"""

import argparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models  # noqa: F401 - registra as tabelas no metadata
from .db import Base, SessionLocal, engine
from .models import (
    Assunto,
    ClasseGramatical,
    ConfiguracaoMao,
    Papel,
    Regiao,
    Sinal,
    Usuario,
    UsuarioPapel,
    Verbete,
)
from .security import gerar_hash

# Contas de teste do protótipo (não use estas senhas em produção).
USUARIOS = [
    ("Administração", "admin@dicionario.test", "admin12345", [Papel.ADMINISTRADOR]),
    ("Carla Curadora", "curadora@dicionario.test", "curadora123", [Papel.CURADOR, Papel.COLABORADOR]),
    ("Caio Curador", "curador@dicionario.test", "curador123", [Papel.CURADOR, Papel.COLABORADOR]),
    ("Ana Colaboradora", "colaboradora@dicionario.test", "colabora123", [Papel.COLABORADOR]),
]

UFS = [
    ("AC", "Acre"), ("AL", "Alagoas"), ("AP", "Amapá"), ("AM", "Amazonas"), ("BA", "Bahia"),
    ("CE", "Ceará"), ("DF", "Distrito Federal"), ("ES", "Espírito Santo"), ("GO", "Goiás"),
    ("MA", "Maranhão"), ("MT", "Mato Grosso"), ("MS", "Mato Grosso do Sul"), ("MG", "Minas Gerais"),
    ("PA", "Pará"), ("PB", "Paraíba"), ("PR", "Paraná"), ("PE", "Pernambuco"), ("PI", "Piauí"),
    ("RJ", "Rio de Janeiro"), ("RN", "Rio Grande do Norte"), ("RS", "Rio Grande do Sul"),
    ("RO", "Rondônia"), ("RR", "Roraima"), ("SC", "Santa Catarina"), ("SP", "São Paulo"),
    ("SE", "Sergipe"), ("TO", "Tocantins"),
]

CLASSES = ["Substantivo", "Verbo", "Adjetivo", "Advérbio", "Pronome", "Numeral", "Preposição",
           "Conjunção", "Interjeição", "Locução"]

ASSUNTOS = ["Alimento", "Animal", "Casa", "Corpo humano", "Cores", "Escola", "Família", "Lugar",
            "Natureza", "Profissão", "Sentimento", "Tempo", "Transporte"]

# Descrições textuais servem de texto alternativo (WCAG 1.1.1). Sem imagens no seed.
MAOS = [
    ("CM01", "Mão fechada, polegar ao lado do indicador (letra A)"),
    ("CM02", "Mão aberta, dedos unidos e estendidos (letra B)"),
    ("CM03", "Mão curvada em forma de C"),
    ("CM04", "Indicador estendido, demais dedos fechados"),
    ("CM05", "Indicador e médio estendidos e separados (letra V)"),
    ("CM06", "Mão aberta, dedos estendidos e separados"),
    ("CM07", "Polegar e indicador se tocando em círculo (letra O / F)"),
    ("CM08", "Polegar e mínimo estendidos (letra Y)"),
    ("CM09", "Mão fechada com polegar estendido para cima"),
    ("CM10", "Indicador curvado em gancho (letra X)"),
]

# (palavra, acepção, classe, assunto, [(UF, mão, exemplo, exemplo em Libras, descrição)])
# ATENÇÃO: dados ilustrativos para o protótipo. As descrições dos sinais NÃO foram revisadas
# por especialista em Libras e não devem ser usadas como referência.
VERBETES = [
    ("Pai", "Homem em relação aos seus filhos; genitor.", "Substantivo", "Família", [
        ("NAC", "CM04", "Meu pai trabalha no hospital.", "MEU PAI TRABALHAR HOSPITAL",
         "Indicador toca a testa e depois desce até a frente do queixo."),
        ("RS", "CM06", "O pai dela chegou cedo.", "PAI DELA CHEGAR CEDO",
         "Mão aberta toca o queixo duas vezes, com os dedos separados."),
        ("RJ", "CM01", "O pai ensinou o filho a andar de bicicleta.", "PAI ENSINAR FILHO BICICLETA",
         "Mão em A toca o lado do queixo e se afasta para a frente."),
    ]),
    ("Mãe", "Mulher em relação aos seus filhos; genitora.", "Substantivo", "Família", [
        ("NAC", "CM02", "Minha mãe cozinha muito bem.", "MINHA MÃE COZINHAR BEM",
         "Ponta dos dedos da mão em B toca o queixo e depois a bochecha."),
    ]),
    ("Abóbora", "Fruto comestível, muito usado em preparações salgadas e doces.", "Substantivo", "Alimento", [
        ("NAC", "CM03", "Fizemos sopa de abóbora no jantar.", "JANTAR SOPA ABÓBORA NÓS FAZER",
         "Mãos em C, uma de frente para a outra, desenham o formato redondo do fruto."),
        ("NAC", "CM06", "A abóbora da horta já está madura.", "HORTA ABÓBORA MADURA JÁ",
         "Mão aberta bate levemente duas vezes sobre o dorso da outra mão fechada."),
    ]),
    ("Banco", "Assento comprido, com ou sem encosto, para várias pessoas.", "Substantivo", "Casa", [
        ("NAC", "CM05", "Sentei no banco da praça.", "PRAÇA BANCO EU SENTAR",
         "Indicador e médio de uma mão se apoiam sobre os da outra mão, na horizontal."),
    ]),
    ("Banco", "Instituição financeira que guarda dinheiro e faz empréstimos.", "Substantivo", "Lugar", [
        ("NAC", "CM08", "Preciso ir ao banco pagar uma conta.", "BANCO EU PRECISAR IR PAGAR CONTA",
         "Mão em Y gira à frente do corpo, perto da cintura."),
    ]),
    ("Escola", "Estabelecimento onde se ensina e se aprende.", "Substantivo", "Escola", [
        ("NAC", "CM02", "A escola fica perto de casa.", "ESCOLA PERTO CASA",
         "Mãos abertas batem uma na outra duas vezes, palmas para baixo e para cima."),
    ]),
    ("Gato", "Pequeno mamífero doméstico, de pelo macio e bigodes.", "Substantivo", "Animal", [
        ("NAC", "CM07", "O gato dorme no sofá.", "GATO DORMIR SOFÁ",
         "Polegar e indicador unidos puxam um bigode imaginário ao lado da boca."),
    ]),
    ("Amar", "Ter amor, afeição profunda por alguém ou algo.", "Verbo", "Sentimento", [
        ("NAC", "CM01", "Eu amo minha família.", "EU AMAR MINHA FAMÍLIA",
         "Mãos fechadas cruzadas sobre o peito, junto ao coração."),
    ]),
    ("Azul", "Da cor do céu sem nuvens.", "Adjetivo", "Cores", [
        ("NAC", "CM02", "Comprei uma camisa azul.", "CAMISA AZUL EU COMPRAR",
         "Mão em B balança levemente para os lados à frente do ombro."),
    ]),
    ("Ônibus", "Veículo grande para transporte coletivo de passageiros.", "Substantivo", "Transporte", [
        ("NAC", "CM03", "Vou de ônibus para o trabalho.", "EU IR TRABALHO ÔNIBUS",
         "Mãos em C, uma atrás da outra, avançam juntas para a frente."),
        ("SC", "CM02", "O ônibus atrasou hoje.", "HOJE ÔNIBUS ATRASAR",
         "Mãos abertas paralelas, palmas para dentro, avançam para a frente."),
    ]),
]


def _por_nome(db: Session, modelo, campo: str) -> dict:
    return {getattr(obj, campo): obj for obj in db.scalars(select(modelo))}


def popular(db: Session) -> None:
    for nome, email, senha, papeis in USUARIOS:
        usuario = Usuario(nome=nome, email=email, senha_hash=gerar_hash(senha))
        usuario.papeis_rel = [UsuarioPapel(papel=p) for p in papeis]
        db.add(usuario)
    db.add(Regiao(sigla="NAC", nome="Nacional"))
    db.add_all(Regiao(sigla=s, nome=n) for s, n in UFS)
    db.add_all(ClasseGramatical(nome=n) for n in CLASSES)
    db.add_all(Assunto(nome=n) for n in ASSUNTOS)
    db.add_all(ConfiguracaoMao(codigo=c, descricao=d) for c, d in MAOS)
    db.flush()

    regioes = _por_nome(db, Regiao, "sigla")
    classes = _por_nome(db, ClasseGramatical, "nome")
    assuntos = _por_nome(db, Assunto, "nome")
    maos = _por_nome(db, ConfiguracaoMao, "codigo")
    for palavra, acepcao, classe, assunto, sinais in VERBETES:
        verbete = Verbete(acepcao=acepcao, classe_gramatical=classes[classe], assunto=assuntos[assunto])
        verbete.definir_palavra(palavra)
        db.add(verbete)
        for i, (uf, mao, exemplo, exemplo_libras, descricao) in enumerate(sinais):
            db.add(Sinal(verbete=verbete, regiao=regioes[uf], padrao=i == 0, configuracao_mao=maos[mao],
                         exemplo=exemplo, exemplo_libras=exemplo_libras, descricao=descricao))
    db.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--recriar", action="store_true", help="apaga e recria todas as tabelas")
    args = parser.parse_args()

    if args.recriar:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(Usuario).limit(1)) is not None:
            print("O banco já tem dados; seed ignorado (use --recriar para começar do zero).")
            return
        popular(db)
    print("Banco criado e populado. Contas de teste:")
    for nome, email, senha, papeis in USUARIOS:
        print(f"  {email:32} senha: {senha:12} ({', '.join(p.value.lower() for p in papeis)})")


if __name__ == "__main__":
    main()
