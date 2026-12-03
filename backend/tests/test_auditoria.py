"""Testes das correções feitas na auditoria do TCC (textos, erros tratados e permissões)."""

import asyncio

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.api import auth as auth_api
from app.api import integracoes as integracoes_api
from app.api import pedidos as pedidos_api
from app.api import produtos as produtos_api
from app.db.migrations import ensure_runtime_migrations
from app.db.session import Base, get_db
from app.models.pedido import Pedido
from app.models.produto import Produto
from app.models.usuario import Usuario
from app.services import cep as cep_service
from app.services.auth import seed_usuarios, hash_senha


def montar_app():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Sessao = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    with Sessao() as db:
        seed_usuarios(db, "Senha@123")
        db.add(Usuario(nome="Helena", username="helena", senhaHash=hash_senha("Senha@123"), perfil="Vendedor", vendedor="Helena"))
        db.add(Produto(nome="5L M2", estoqueAtual=100))
        db.add(Pedido(id=1, cliente="Cliente A", produto="5L M2", quantidade=10, vendedor="Helena", status="Novo pedido"))
        db.commit()

    app = FastAPI()
    for modulo in (auth_api, pedidos_api, produtos_api, integracoes_api):
        app.include_router(modulo.router, prefix="/api")

    def override_db():
        db = Sessao()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    return TestClient(app)


def entrar(client, usuario):
    resposta = client.post("/api/auth/login", json={"username": usuario, "senha": "Senha@123"})
    assert resposta.status_code == 200, resposta.text
    return {"Authorization": f"Bearer {resposta.json()['accessToken']}"}


@pytest.fixture()
def client():
    return montar_app()


def test_produto_com_nome_repetido_devolve_409_com_mensagem(client):
    estoque = entrar(client, "estoque")
    repetido = client.post("/api/produtos", headers=estoque, json={"nome": "5L M2"})
    assert repetido.status_code == 409
    assert repetido.json()["detail"] == "Já existe um produto cadastrado com este nome"

    novo = client.post("/api/produtos", headers=estoque, json={"nome": "Pote 1kg"}).json()
    renomeado = client.patch(f"/api/produtos/{novo['id']}", headers=estoque, json={"nome": "5L M2"})
    assert renomeado.status_code == 409


@pytest.mark.parametrize("perfil", ["helena", "estoque", "clientes", "inteligencia"])
def test_perfis_sem_botao_de_cancelar_nao_cancelam_pedido(client, perfil):
    resposta = client.delete("/api/pedidos/1", headers=entrar(client, perfil))
    assert resposta.status_code == 403


@pytest.mark.parametrize("perfil", ["comercial", "pcp", "admin"])
def test_perfis_operacionais_continuam_cancelando_pedido(client, perfil):
    assert client.delete("/api/pedidos/1", headers=entrar(client, perfil)).status_code == 204


def test_cep_indisponivel_devolve_503_em_portugues(client, monkeypatch):
    class ClienteSemRede:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url):
            raise httpx.ConnectTimeout("sem rede")

    monkeypatch.setattr(cep_service.httpx, "AsyncClient", ClienteSemRede)
    resposta = client.get("/api/integracoes/cep/80010000", headers=entrar(client, "comercial"))
    assert resposta.status_code == 503
    assert "indisponível" in resposta.json()["detail"]


def test_cep_invalido_tem_mensagem_acentuada():
    with pytest.raises(ValueError, match="O CEP deve conter 8 dígitos"):
        asyncio.run(cep_service.consultar_cep("123"))


def test_pedidos_com_nota_de_outra_empresa_passam_a_nf_markaplast():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE pedidos (id INTEGER PRIMARY KEY, faturamento VARCHAR(80))"))
        connection.execute(text(
            "INSERT INTO pedidos (id, faturamento) VALUES "
            "(1, 'NF Outra Empresa'), (2, 'NF Markaplast'), (3, 'ROM Gpack'), (4, '')"
        ))

    ensure_runtime_migrations(engine)
    ensure_runtime_migrations(engine)

    with engine.connect() as connection:
        faturamentos = dict(connection.execute(text("SELECT id, faturamento FROM pedidos")).all())
    assert faturamentos == {1: "NF Markaplast", 2: "NF Markaplast", 3: "ROM Gpack", 4: ""}


def test_pre_nfe_com_origem_anterior_passa_a_pre_nfe_markaplast():
    from sqlalchemy.orm import Session

    from app.models.nota_fiscal import NotaFiscalDraft

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    with Session(engine) as db:
        db.add_all([Pedido(id=i, cliente="A", produto="5L M2", quantidade=1) for i in (1, 2, 3)])
        db.flush()
        db.add_all([
            NotaFiscalDraft(pedidoId=1, referencia="PED-1", payload={"origem": "pre_nfe_sistema_anterior", "itens": [{"numero_item": 1}]}),
            NotaFiscalDraft(pedidoId=2, referencia="PED-2", payload={"origem": "pre_nfe_markaplast"}),
            NotaFiscalDraft(pedidoId=3, referencia="PED-3", payload={"origem": "importacao_manual"}),
        ])
        db.commit()

    ensure_runtime_migrations(engine)
    ensure_runtime_migrations(engine)

    with Session(engine) as db:
        payloads = {nota.referencia: nota.payload for nota in db.query(NotaFiscalDraft).all()}
    assert payloads["PED-1"] == {"origem": "pre_nfe_markaplast", "itens": [{"numero_item": 1}]}
    assert payloads["PED-2"] == {"origem": "pre_nfe_markaplast"}
    assert payloads["PED-3"] == {"origem": "importacao_manual"}  # outra origem: não é pré-NF-e do sistema


def test_api_e_pre_nfe_usam_o_nome_markaplast():
    from app.core.config import Settings
    from app.models.pedido import Pedido as PedidoModelo
    from app.services.fiscal import montar_payload_nfe

    assert Settings().app_name == "Markaplast API"
    pedido = PedidoModelo(id=1, cliente="A", produto="5L M2", quantidade=1)
    pedido.data = __import__("datetime").date(2026, 12, 1)
    assert montar_payload_nfe(pedido)["origem"] == "pre_nfe_markaplast"


def test_textos_legados_sem_acento_sao_corrigidos_e_a_migracao_e_idempotente():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE pedidos_historico (id INTEGER PRIMARY KEY, pedido_id INTEGER, tipo VARCHAR(60), "
            "de_valor VARCHAR(120), para_valor VARCHAR(120), usuario VARCHAR(120), observacao TEXT)"
        ))
        connection.execute(text(
            "CREATE TABLE movimentos_estoque (id INTEGER PRIMARY KEY, produto_id INTEGER, pedido_id INTEGER, tipo VARCHAR(40), "
            "quantidade INTEGER, saldo_anterior INTEGER, saldo_posterior INTEGER, observacao TEXT)"
        ))
        connection.execute(
            text(
                "INSERT INTO pedidos_historico (pedido_id, tipo, de_valor, para_valor, usuario, observacao) VALUES "
                "(1, 'Criacao', '', 'Novo pedido', 'Sistema', 'Pedido cadastrado pelo Comercial.'), "
                "(1, 'Edicao', '', '', 'pcp', 'Pedido atualizado.'), "
                "(1, 'Status', 'Prontos', 'Pronto para o envio', 'Sistema', 'Pedido vinculado a carga Norte.'), "
                "(1, 'Cancelamento', 'Nota emitida', 'Cancelado', 'fiscal', "
                "'Nota PED-1 excluida em modulo fiscal. Pedido cancelado e mercadoria devolvida ao estoque.')"
            )
        )
        connection.execute(
            text(
                "INSERT INTO movimentos_estoque (produto_id, pedido_id, tipo, quantidade, saldo_anterior, saldo_posterior, observacao) "
                "VALUES (1, 1, 'Reserva', 1, 0, 0, 'Reserva automatica do pedido #1'), "
                "(1, 1, 'Liberacao', 1, 0, 0, 'Liberacao de reserva do pedido #1')"
            )
        )

    ensure_runtime_migrations(engine)
    ensure_runtime_migrations(engine)  # segunda execução não pode estragar nada

    with engine.connect() as connection:
        historico = connection.execute(text("SELECT tipo, observacao FROM pedidos_historico ORDER BY id")).all()
        movimentos = connection.execute(text("SELECT tipo, observacao FROM movimentos_estoque ORDER BY id")).all()

    assert [linha[0] for linha in historico] == ["Criação", "Edição", "Status", "Cancelamento"]
    assert historico[2][1] == "Pedido vinculado à carga Norte."
    assert historico[3][1].startswith("Nota PED-1 excluída em módulo fiscal.")
    assert movimentos[0] == ("Reserva", "Reserva automática do pedido #1")
    # O tipo do movimento é um código usado pela regra de estoque: continua igual.
    assert movimentos[1] == ("Liberacao", "Liberação de reserva do pedido #1")
