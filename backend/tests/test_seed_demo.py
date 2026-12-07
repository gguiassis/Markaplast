from decimal import Decimal

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import selectinload, sessionmaker

from app import models  # noqa: F401
from app.db.session import Base
from app.models.carga import Carga
from app.models.cliente import Cliente
from app.models.demo_seed import DemoSeedRun
from app.models.meta import Meta
from app.models.nota_fiscal import NotaFiscalDraft
from app.models.pedido import Pedido
from app.models.produto import MovimentoEstoque, Produto
from app.services.regras import valor_total_pedido
from app.services.seed import seed_produtos
from app.services.seed_demo import DEMO_SEED_KEY, restore_demo_data, seed_demo_data


def _make_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    return engine, sessionmaker(bind=engine)()


def _count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def _load_demo(db):
    seed_produtos(db)
    assert seed_demo_data(db) is True


def test_seed_demo_populates_coherent_persistent_data_and_is_idempotent():
    engine, db = _make_session()
    try:
        _load_demo(db)
        db.close()
        db = sessionmaker(bind=engine)()

        pedidos = db.scalars(select(Pedido).options(selectinload(Pedido.itens))).all()
        faturados = [pedido for pedido in pedidos if pedido.status == "Nota emitida"]
        ativos = [pedido for pedido in pedidos if pedido.status != "Cancelado"]
        abertos = [pedido for pedido in ativos if pedido.status != "Nota emitida"]
        pagos = [pedido for pedido in faturados if pedido.statusFinanceiro == "Pago"]
        pendentes = [pedido for pedido in faturados if pedido.statusFinanceiro != "Pago"]
        produto_faturado = db.scalar(select(Produto).where(Produto.nome == "5L M2"))
        produto_reservado = db.scalar(select(Produto).where(Produto.nome == "1L oval"))

        assert _count(db, Cliente) == 6
        assert len(pedidos) == 12
        assert round(sum(valor_total_pedido(pedido) for pedido in abertos), 2) == 70520.0
        assert round(sum(valor_total_pedido(pedido) for pedido in ativos), 2) == 153185.0
        assert round(sum(valor_total_pedido(pedido) for pedido in faturados), 2) == 82665.0
        assert round(sum(valor_total_pedido(pedido) for pedido in pagos), 2) == 67755.0
        assert round(sum(valor_total_pedido(pedido) for pedido in pendentes), 2) == 14910.0
        assert len(faturados) == 4
        assert len(pagos) == 3
        assert len(pendentes) == 1
        assert produto_faturado.estoqueAtual == 3000
        assert produto_reservado.estoqueReservado == 6800
        assert _count(db, MovimentoEstoque) > 0
        assert _count(db, Carga) == 1
        assert _count(db, NotaFiscalDraft) == 2
        assert _count(db, Meta) == 5
        assert db.get(DemoSeedRun, DEMO_SEED_KEY) is not None
        assert seed_demo_data(db) is False
        assert _count(db, Pedido) == 12
    finally:
        db.close()
        engine.dispose()


def test_seed_refuses_nonempty_business_database_without_persisting_marker():
    engine, db = _make_session()
    try:
        seed_produtos(db)
        db.add(Cliente(nome="Cliente já existente"))
        db.commit()

        with pytest.raises(RuntimeError, match="sem dados comerciais"):
            seed_demo_data(db)

        assert _count(db, Cliente) == 1
        assert db.get(DemoSeedRun, DEMO_SEED_KEY) is None
    finally:
        db.close()
        engine.dispose()


def test_demo_reset_recreates_baseline_but_refuses_external_clients():
    engine, db = _make_session()
    try:
        _load_demo(db)
        assert restore_demo_data(db) is True
        assert _count(db, Cliente) == 6
        assert _count(db, Pedido) == 12
        assert _count(db, MovimentoEstoque) > 0

        db.add(Cliente(nome="Cliente externo"))
        db.commit()
        with pytest.raises(RuntimeError, match="clientes fora"):
            restore_demo_data(db)

        assert _count(db, Cliente) == 7
        assert db.get(DemoSeedRun, DEMO_SEED_KEY) is not None
    finally:
        db.close()
        engine.dispose()
