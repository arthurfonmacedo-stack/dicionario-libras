from datetime import datetime, timedelta, timezone

from app.db import SessionLocal
from app.models import StatusVideo, Video
from app.services.midia import executar_descartes


def _catalogo(cliente):
    c = cliente.get("/api/catalogo").json()
    return {
        "subst": next(x["id"] for x in c["classes_gramaticais"] if x["nome"] == "Substantivo"),
        "animal": next(x["id"] for x in c["assuntos"] if x["nome"] == "Animal"),
        "nac": next(x["id"] for x in c["regioes"] if x["sigla"] == "NAC"),
        "sc": next(x["id"] for x in c["regioes"] if x["sigla"] == "SC"),
        "cm01": next(x["id"] for x in c["configuracoes_mao"] if x["codigo"] == "CM01"),
    }


def _nova_proposta(cliente, headers, **extra):
    cat = _catalogo(cliente)
    dados = {
        "tipo": "NOVO_VERBETE", "palavra": "Capivara", "acepcao": "Maior roedor do mundo.",
        "classe_gramatical_id": cat["subst"], "assunto_id": cat["animal"], "regiao_id": cat["nac"],
        "configuracao_mao_id": cat["cm01"], "descricao": "Mão fechada faz o focinho.",
        "exemplo": "Vi uma capivara no rio.", **extra,
    }
    r = cliente.post("/api/propostas", json=dados, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def _enviar_video(cliente, headers, pid, video, nome="sinal.mp4", **consent):
    form = {"aceite_termo": "true", "nome_titular": "Ana", "maior_de_idade": "true", **consent}
    return cliente.post(f"/api/propostas/{pid}/video", headers=headers, data=form,
                        files={"arquivo": (nome, video, "video/mp4")})


def _proposta_pendente(cliente, headers, video, **extra):
    p = _nova_proposta(cliente, headers, **extra)
    r = _enviar_video(cliente, headers, p["id"], video)
    assert r.status_code == 200, r.text
    r = cliente.post(f"/api/propostas/{p['id']}/enviar", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def test_fluxo_completo_com_ajustes_e_aprovacao(cliente, colaboradora, curadora, video_teste):
    p = _nova_proposta(cliente, colaboradora)
    assert p["status"] == "RASCUNHO"
    assert "vídeo" in p["pendencias"]
    assert cliente.post(f"/api/propostas/{p['id']}/enviar", headers=colaboradora).status_code == 422

    r = _enviar_video(cliente, colaboradora, p["id"], video_teste)
    assert r.status_code == 200, r.text
    # A conversão roda em segundo plano; no TestClient ela termina antes da próxima requisição.
    p = cliente.get(f"/api/propostas/{p['id']}", headers=colaboradora).json()
    assert p["video"]["status"] == "PRONTO", p["video"]
    assert p["video"]["url"].endswith(".mp4")
    assert p["consentimento"]["nome_titular"] == "Ana"
    assert p["pendencias"] == []

    p = cliente.post(f"/api/propostas/{p['id']}/enviar", headers=colaboradora).json()
    assert p["status"] == "PENDENTE"

    notif = cliente.get("/api/notificacoes", headers=curadora).json()
    assert "CAPIVARA" in notif[0]["mensagem"].upper()
    fila = cliente.get("/api/propostas/pendentes", headers=curadora).json()
    assert [x["id"] for x in fila] == [p["id"]]
    assert cliente.get("/api/propostas/pendentes", headers=colaboradora).status_code == 403

    # Pedir ajustes exige justificativa.
    sem = cliente.post(f"/api/propostas/{p['id']}/avaliar", json={"decisao": "PEDIR_AJUSTES"}, headers=curadora)
    assert sem.status_code == 422
    p = cliente.post(f"/api/propostas/{p['id']}/avaliar",
                     json={"decisao": "PEDIR_AJUSTES", "comentario": "Melhore a descrição."}, headers=curadora).json()
    assert p["status"] == "AJUSTES_SOLICITADOS"
    assert p["avaliacoes"][0]["comentario"] == "Melhore a descrição."

    # Colaboradora corrige e reenvia (RF16).
    r = cliente.patch(f"/api/propostas/{p['id']}", json={"descricao": "Mão em A perto do nariz."}, headers=colaboradora)
    assert r.status_code == 200
    p = cliente.post(f"/api/propostas/{p['id']}/enviar", headers=colaboradora).json()
    assert p["status"] == "PENDENTE"

    p = cliente.post(f"/api/propostas/{p['id']}/avaliar", json={"decisao": "APROVAR"}, headers=curadora).json()
    assert p["status"] == "APROVADA"
    assert len(p["avaliacoes"]) == 2

    verbete = cliente.get(f"/api/verbetes/{p['sinal_publicado_verbete_id']}").json()
    assert verbete["palavra"] == "CAPIVARA"
    assert verbete["sinais"][0]["padrao"] is True
    assert verbete["sinais"][0]["video"]["url"].endswith(".mp4")
    assert verbete["sinais"][0]["descricao"] == "Mão em A perto do nariz."

    msgs = [n["mensagem"] for n in cliente.get("/api/notificacoes", headers=colaboradora).json()]
    assert any("aprovada" in m for m in msgs) and any("ajustes" in m for m in msgs)
    historico = cliente.get(f"/api/verbetes/{verbete['id']}/historico", headers=curadora).json()
    assert historico[0]["acao"] == "VERBETE_CRIADO"


def test_variacao_entra_no_verbete_existente(cliente, colaboradora, curadora, video_teste):
    gato = cliente.get("/api/verbetes/mesma-palavra", params={"palavra": "gato"}).json()
    assert len(gato) == 1
    cat = _catalogo(cliente)
    p = _proposta_pendente(cliente, colaboradora, video_teste, tipo="VARIACAO",
                           verbete_existente_id=gato[0]["id"], regiao_id=cat["sc"])
    cliente.post(f"/api/propostas/{p['id']}/avaliar", json={"decisao": "APROVAR"}, headers=curadora)
    sinais = cliente.get(f"/api/verbetes/{gato[0]['id']}").json()["sinais"]
    assert [(s["regiao"]["sigla"], s["padrao"]) for s in sinais] == [("NAC", True), ("SC", False)]


def test_mesma_palavra_e_acepcao_nao_vira_verbete_novo(cliente, colaboradora, curadora, video_teste):
    p = _proposta_pendente(cliente, colaboradora, video_teste, palavra="gato",
                           acepcao="Pequeno mamífero doméstico, de pelo macio e bigodes.")
    r = cliente.post(f"/api/propostas/{p['id']}/avaliar", json={"decisao": "APROVAR"}, headers=curadora)
    assert r.status_code == 409


def test_curador_nao_avalia_a_propria_proposta(cliente, curadora, curador, video_teste):
    p = _proposta_pendente(cliente, curadora, video_teste)
    assert cliente.get("/api/propostas/pendentes", headers=curadora).json()[0]["id"] == p["id"]
    proprio = cliente.post(f"/api/propostas/{p['id']}/avaliar", json={"decisao": "APROVAR"}, headers=curadora)
    assert proprio.status_code == 403
    outro = cliente.post(f"/api/propostas/{p['id']}/avaliar", json={"decisao": "APROVAR"}, headers=curador)
    assert outro.status_code == 200
    # Só o outro curador foi notificado da proposta nova.
    assert not any("Nova proposta" in n["mensagem"] for n in cliente.get("/api/notificacoes", headers=curadora).json())


def test_rejeicao_agenda_e_executa_descarte(cliente, colaboradora, curadora, video_teste):
    p = _proposta_pendente(cliente, colaboradora, video_teste)
    sem = cliente.post(f"/api/propostas/{p['id']}/avaliar", json={"decisao": "REJEITAR", "comentario": " "}, headers=curadora)
    assert sem.status_code == 422
    p = cliente.post(f"/api/propostas/{p['id']}/avaliar",
                     json={"decisao": "REJEITAR", "comentario": "Sinal não corresponde."}, headers=curadora).json()
    assert p["status"] == "REJEITADA"
    assert cliente.patch(f"/api/propostas/{p['id']}", json={"exemplo": "x"}, headers=colaboradora).status_code == 409

    with SessionLocal() as db:
        video = db.get(Video, p["video"]["id"])
        prazo = video.descarte_em.replace(tzinfo=video.descarte_em.tzinfo or timezone.utc)
        assert timedelta(days=29) < prazo - datetime.now(timezone.utc) <= timedelta(days=30)
        assert executar_descartes(db) == 0  # ainda no prazo
        video.descarte_em = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
        assert executar_descartes(db) == 1
        assert db.get(Video, p["video"]["id"]).status == StatusVideo.REMOVIDO


def test_termo_e_consentimento_de_menor(cliente, colaboradora, video_teste):
    p = _nova_proposta(cliente, colaboradora)
    assert "uso de imagem" in cliente.get("/api/propostas/termo").json()["texto"]

    recusou = _enviar_video(cliente, colaboradora, p["id"], video_teste, aceite_termo="false")
    assert recusou.status_code == 400

    menor = _enviar_video(cliente, colaboradora, p["id"], video_teste, maior_de_idade="false")
    assert menor.status_code == 400 and "responsável" in menor.json()["detail"]

    ok = _enviar_video(cliente, colaboradora, p["id"], video_teste, maior_de_idade="false",
                       nome_responsavel="Maria", aceite_responsavel="true")
    assert ok.status_code == 200
    assert ok.json()["consentimento"]["nome_responsavel"] == "Maria"


def test_video_invalido(cliente, colaboradora):
    p = _nova_proposta(cliente, colaboradora)
    r = _enviar_video(cliente, colaboradora, p["id"], b"nao sou video", nome="sinal.txt")
    assert r.status_code == 415 and "Formato" in r.json()["detail"]
    r = _enviar_video(cliente, colaboradora, p["id"], b"nao sou video, so finjo", nome="sinal.mp4")
    assert r.status_code == 415


def test_outra_pessoa_nao_mexe_na_proposta(cliente, colaboradora, curador):
    p = _nova_proposta(cliente, colaboradora)
    assert cliente.patch(f"/api/propostas/{p['id']}", json={"exemplo": "x"}, headers=curador).status_code == 403
    novo = cliente.post("/api/auth/cadastro", json={"nome": "Zé", "email": "ze@x.com", "senha": "12345678"}).json()
    outro = {"Authorization": f"Bearer {novo['token']}"}
    assert cliente.get(f"/api/propostas/{p['id']}", headers=outro).status_code == 403
    assert cliente.get(f"/api/propostas/{p['id']}", headers=curador).status_code == 200


def test_cancelar_rascunho(cliente, colaboradora):
    p = _nova_proposta(cliente, colaboradora)
    r = cliente.post(f"/api/propostas/{p['id']}/cancelar", headers=colaboradora)
    assert r.json()["status"] == "CANCELADA"
    assert cliente.post(f"/api/propostas/{p['id']}/enviar", headers=colaboradora).status_code == 409
