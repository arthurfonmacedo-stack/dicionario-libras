def _id_verbete(cliente, palavra, acepcao_contem=""):
    itens = cliente.get("/api/verbetes", params={"q": palavra}).json()["itens"]
    return next(v["id"] for v in itens if v["palavra"] == palavra.upper() and acepcao_contem in v["acepcao"])


def test_busca_ignora_acento_e_maiusculas(cliente):
    r = cliente.get("/api/verbetes", params={"q": "abobora"}).json()
    assert [v["palavra"] for v in r["itens"]] == ["ABÓBORA"]


def test_busca_por_letra_assunto_e_mao(cliente):
    catalogo = cliente.get("/api/catalogo").json()
    familia = next(a["id"] for a in catalogo["assuntos"] if a["nome"] == "Família")
    palavras = {v["palavra"] for v in cliente.get("/api/verbetes", params={"assunto_id": familia}).json()["itens"]}
    assert palavras == {"PAI", "MÃE"}

    letra_a = [v["palavra"] for v in cliente.get("/api/verbetes", params={"letra": "a"}).json()["itens"]]
    assert "ABÓBORA" in letra_a and "AZUL" in letra_a and "PAI" not in letra_a

    cm03 = next(m["id"] for m in catalogo["configuracoes_mao"] if m["codigo"] == "CM03")
    palavras = {v["palavra"] for v in cliente.get("/api/verbetes", params={"configuracao_mao_id": cm03}).json()["itens"]}
    assert palavras == {"ABÓBORA", "ÔNIBUS"}


def test_homonimos_sao_verbetes_diferentes(cliente):
    itens = cliente.get("/api/verbetes", params={"q": "banco"}).json()["itens"]
    assert len(itens) == 2
    assert len({v["acepcao"] for v in itens}) == 2


def test_verbete_mostra_variacoes_com_padrao_primeiro(cliente):
    verbete = cliente.get(f"/api/verbetes/{_id_verbete(cliente, 'pai')}").json()
    assert [s["regiao"]["sigla"] for s in verbete["sinais"]] == ["NAC", "RJ", "RS"]
    assert verbete["sinais"][0]["padrao"] is True
    assert all(s["descricao"] for s in verbete["sinais"])


def test_verbete_inexistente(cliente):
    assert cliente.get("/api/verbetes/9999").status_code == 404


def test_edicao_pelo_curador_gera_historico(cliente, curadora, colaboradora):
    vid = _id_verbete(cliente, "gato")
    assert cliente.patch(f"/api/verbetes/{vid}", json={"acepcao": "x"}, headers=colaboradora).status_code == 403
    assert cliente.patch(f"/api/verbetes/{vid}", json={"acepcao": "x"}).status_code == 401

    r = cliente.patch(f"/api/verbetes/{vid}", json={"acepcao": "Felino doméstico."}, headers=curadora)
    assert r.status_code == 200 and r.json()["acepcao"] == "Felino doméstico."
    historico = cliente.get(f"/api/verbetes/{vid}/historico", headers=curadora).json()
    assert historico[0]["acao"] == "VERBETE_EDITADO"
    assert historico[0]["autor"] == "Carla Curadora"
    assert "Felino doméstico." in historico[0]["descricao"]


def test_definir_padrao_e_excluir_sinais(cliente, curadora):
    vid = _id_verbete(cliente, "pai")
    sinais = cliente.get(f"/api/verbetes/{vid}").json()["sinais"]
    rs = next(s for s in sinais if s["regiao"]["sigla"] == "RS")
    assert cliente.post(f"/api/sinais/{rs['id']}/padrao", headers=curadora).status_code == 200
    sinais = cliente.get(f"/api/verbetes/{vid}").json()["sinais"]
    assert [s["regiao"]["sigla"] for s in sinais if s["padrao"]] == ["RS"]

    # Excluir o padrão promove outro; excluir o último exclui o verbete.
    for s in sinais:
        assert cliente.delete(f"/api/sinais/{s['id']}", headers=curadora).status_code == 204
        restante = cliente.get(f"/api/verbetes/{vid}")
        if restante.status_code == 200:
            assert sum(x["padrao"] for x in restante.json()["sinais"]) == 1
    assert cliente.get(f"/api/verbetes/{vid}").status_code == 404
    acoes = [h["acao"] for h in cliente.get(f"/api/verbetes/{vid}/historico", headers=curadora).json()]
    assert acoes[0] == "VERBETE_EXCLUIDO"


def test_cadastro_cria_colaborador(cliente):
    r = cliente.post("/api/auth/cadastro", json={"nome": "Bia", "email": "Bia@Exemplo.com", "senha": "senhasegura"})
    assert r.status_code == 201
    assert r.json()["usuario"]["papeis"] == ["COLABORADOR"]
    repetido = cliente.post("/api/auth/cadastro", json={"nome": "Bia", "email": "bia@exemplo.com", "senha": "outrasenha"})
    assert repetido.status_code == 409
    assert cliente.post("/api/auth/login", json={"email": "bia@exemplo.com", "senha": "errada!!"}).status_code == 401
