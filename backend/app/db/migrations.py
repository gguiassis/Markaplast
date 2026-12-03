from sqlalchemy import JSON, inspect, select, text, update
from sqlalchemy import column as coluna_sql
from sqlalchemy import table as tabela_sql
from sqlalchemy.engine import Engine


PEDIDOS_COLUMNS = {
    "cep": "VARCHAR(16) NOT NULL DEFAULT ''",
    "logradouro": "VARCHAR(180) NOT NULL DEFAULT ''",
    "numero": "VARCHAR(32) NOT NULL DEFAULT ''",
    "bairro": "VARCHAR(120) NOT NULL DEFAULT ''",
    "uf": "VARCHAR(2) NOT NULL DEFAULT ''",
    "pcp_previsao_producao": "VARCHAR(120) NOT NULL DEFAULT ''",
    "pcp_previsao_pronto": "VARCHAR(120) NOT NULL DEFAULT ''",
    "pcp_quantidade_produzida": "INTEGER NOT NULL DEFAULT 0",
    "pcp_observacoes": "TEXT NOT NULL DEFAULT ''",
    "data_emissao": "DATE",
    "numero_nota": "VARCHAR(40) NOT NULL DEFAULT ''",
}


PRODUTOS_COLUMNS = {
    "capacidade": "VARCHAR(40) NOT NULL DEFAULT ''",
    "modelo": "VARCHAR(60) NOT NULL DEFAULT ''",
    "peso": "VARCHAR(40) NOT NULL DEFAULT ''",
    "alca": "VARCHAR(3) NOT NULL DEFAULT 'nao'",
}


USUARIOS_COLUMNS = {
    "vendedor": "VARCHAR(80) NOT NULL DEFAULT ''",
}


CLIENTES_COLUMNS = {
    "vendedor": "VARCHAR(80) NOT NULL DEFAULT ''",
}


TIMESTAMP_TABLES = {
    "produtos": ("created_at", "updated_at"),
}


def _repair_timestamp_columns(engine: Engine, inspector) -> None:
    for table_name, column_names in TIMESTAMP_TABLES.items():
        if not inspector.has_table(table_name):
            continue

        existing_columns = {column["name"] for column in inspector.get_columns(table_name)}
        with engine.begin() as connection:
            for column_name in column_names:
                if column_name not in existing_columns:
                    continue

                connection.execute(
                    text(
                        f"UPDATE {table_name} "
                        f"SET {column_name} = CURRENT_TIMESTAMP "
                        f"WHERE {column_name} IS NULL"
                    )
                )

                if engine.dialect.name == "postgresql":
                    connection.execute(text(f"ALTER TABLE {table_name} ALTER COLUMN {column_name} SET DEFAULT now()"))
                    connection.execute(text(f"ALTER TABLE {table_name} ALTER COLUMN {column_name} SET NOT NULL"))


def _add_missing_columns(engine: Engine, inspector, table_name: str, columns: dict[str, str]) -> None:
    if not inspector.has_table(table_name):
        return

    existing_columns = {column["name"] for column in inspector.get_columns(table_name)}
    missing_columns = {
        column_name: column_definition
        for column_name, column_definition in columns.items()
        if column_name not in existing_columns
    }
    if not missing_columns:
        return

    with engine.begin() as connection:
        for column_name, column_definition in missing_columns.items():
            connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition}"))


def _migrate_status_values(engine: Engine, inspector) -> None:
    """Renomeia status antigos e colapsa a trilha de entrega legada. Idempotente (seguro a cada boot)."""
    if inspector.has_table("pedidos") and "status" in {c["name"] for c in inspector.get_columns("pedidos")}:
        with engine.begin() as connection:
            connection.execute(text("UPDATE pedidos SET status = 'A produzir' WHERE status = 'Vai produzir'"))
            connection.execute(text("UPDATE pedidos SET status = 'Prontos' WHERE status = 'Pronto para faturar'"))
            connection.execute(
                text("UPDATE pedidos SET status = 'Nota emitida' WHERE status IN ('Separado para entrega', 'Enviado', 'Finalizado')")
            )
    if inspector.has_table("cargas") and "status_destino" in {c["name"] for c in inspector.get_columns("cargas")}:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "UPDATE cargas SET status_destino = 'Pronto para o envio' "
                    "WHERE status_destino IN ('Pronto para faturar', 'Separado para entrega')"
                )
            )


def _backfill_pedido_itens(engine: Engine, inspector) -> None:
    """Cria o primeiro item dos pedidos antigos. Idempotente e seguro a cada boot."""
    if not inspector.has_table("pedidos") or not inspector.has_table("pedido_itens"):
        return
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO pedido_itens "
                "(pedido_id, ordem, produto, tampa, cor, quantidade, valor, valor_tampa) "
                "SELECT p.id, 0, p.produto, p.tampa, p.cor, p.quantidade, p.valor, p.valor_tampa "
                "FROM pedidos p "
                "WHERE NOT EXISTS (SELECT 1 FROM pedido_itens i WHERE i.pedido_id = p.id)"
            )
        )


# Textos gravados pelo sistema em versões anteriores, sem acentuação. A correção é só de texto
# (nenhum valor usado como regra de negócio muda) e é idempotente: rodar de novo não altera nada.
TEXTOS_LEGADOS_EXATOS = (
    ("pedidos_historico", "tipo", "Criacao", "Criação"),
    ("pedidos_historico", "tipo", "Edicao", "Edição"),
    ("pedidos_historico", "observacao", "Pre-NF-e preparada para provedor fiscal.", "Pré-NF-e preparada para o provedor fiscal."),
    ("pedidos_historico", "observacao", "Nota marcada como emitida no modulo fiscal.", "Nota marcada como emitida no módulo fiscal."),
    ("notas_fiscais", "status", "Enviada para homologacao", "Enviada para homologação"),
)

TEXTOS_LEGADOS_TRECHOS = (
    ("pedidos_historico", "observacao", "Pedido vinculado a carga ", "Pedido vinculado à carga "),
    ("pedidos_historico", "observacao", " excluida em ", " excluída em "),
    ("pedidos_historico", "observacao", " em modulo fiscal.", " em módulo fiscal."),
    ("movimentos_estoque", "observacao", "Reserva automatica do pedido", "Reserva automática do pedido"),
    ("movimentos_estoque", "observacao", "Liberacao de reserva do pedido", "Liberação de reserva do pedido"),
    ("movimentos_estoque", "observacao", "Devolucao ao estoque por exclusao", "Devolução ao estoque por exclusão"),
    ("movimentos_estoque", "observacao", "Estorno da baixa por exclusao", "Estorno da baixa por exclusão"),
    ("movimentos_estoque", "observacao", "Reserva restaurada por exclusao", "Reserva restaurada por exclusão"),
)


def _corrigir_textos_legados(engine: Engine, inspector) -> None:
    # A inspeção acontece antes de abrir a transação: no SQLite a mesma conexão é reaproveitada
    # e inspecionar no meio da transação desfaria os UPDATEs já executados.
    colunas = {
        (tabela, coluna)
        for tabela, coluna, _, _ in TEXTOS_LEGADOS_EXATOS + TEXTOS_LEGADOS_TRECHOS
        if inspector.has_table(tabela) and coluna in {c["name"] for c in inspector.get_columns(tabela)}
    }
    if not colunas:
        return

    with engine.begin() as connection:
        for tabela, coluna, antigo, novo in TEXTOS_LEGADOS_EXATOS:
            if (tabela, coluna) in colunas:
                connection.execute(
                    text(f"UPDATE {tabela} SET {coluna} = :novo WHERE {coluna} = :antigo"),
                    {"novo": novo, "antigo": antigo},
                )
        for tabela, coluna, antigo, novo in TEXTOS_LEGADOS_TRECHOS:
            if (tabela, coluna) in colunas:
                connection.execute(
                    text(f"UPDATE {tabela} SET {coluna} = REPLACE({coluna}, :antigo, :novo) WHERE {coluna} LIKE :filtro"),
                    {"novo": novo, "antigo": antigo, "filtro": f"%{antigo}%"},
                )


def _migrar_faturamento_legado(engine: Engine, inspector) -> None:
    """A única nota fiscal oferecida no faturamento é a "NF Markaplast".

    Pedidos antigos gravados com uma nota em nome de outra empresa ("NF ...") passam a "NF Markaplast".
    "ROM Gpack" e o campo vazio não são tocados. Idempotente: depois da primeira execução não sobra valor antigo.
    """
    if not inspector.has_table("pedidos") or "faturamento" not in {c["name"] for c in inspector.get_columns("pedidos")}:
        return
    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE pedidos SET faturamento = 'NF Markaplast' "
                "WHERE faturamento LIKE 'NF %' AND faturamento <> 'NF Markaplast'"
            )
        )


def _atualizar_origem_pre_nfe(engine: Engine, inspector) -> None:
    """Pré-NF-e geradas com uma origem anterior ("pre_nfe_...") passam a usar a origem atual.

    Idempotente: notas que já estão com a origem atual não são tocadas.
    """
    if not inspector.has_table("notas_fiscais") or "payload" not in {c["name"] for c in inspector.get_columns("notas_fiscais")}:
        return
    from app.services.fiscal import ORIGEM_PRE_NFE

    # Tabela leve com o tipo JSON: o SQLAlchemy converte o conteúdo da mesma forma no PostgreSQL e no SQLite.
    notas = tabela_sql("notas_fiscais", coluna_sql("id"), coluna_sql("payload", JSON))
    with engine.begin() as connection:
        for nota_id, payload in connection.execute(select(notas.c.id, notas.c.payload)).all():
            origem = payload.get("origem") if isinstance(payload, dict) else None
            if isinstance(origem, str) and origem.startswith("pre_nfe_") and origem != ORIGEM_PRE_NFE:
                connection.execute(
                    update(notas).where(notas.c.id == nota_id).values(payload={**payload, "origem": ORIGEM_PRE_NFE})
                )


def _so_digitos(valor) -> str:
    return "".join(char for char in str(valor or "") if char.isdigit())


def _backfill_vendedor_clientes(engine: Engine) -> None:
    """Carga inicial do responsável: o vendedor do pedido mais recente do cliente (por CNPJ, senão nome).

    Roda só no boot em que a coluna nasce, para não refazer atribuições que o admin limpou depois.
    """
    with engine.begin() as connection:
        pedidos = connection.execute(
            text("SELECT cliente, cnpj, vendedor FROM pedidos WHERE vendedor <> '' ORDER BY id DESC")
        ).all()
        por_cnpj: dict[str, str] = {}
        por_nome: dict[str, str] = {}
        for nome, cnpj, vendedor in pedidos:
            por_cnpj.setdefault(_so_digitos(cnpj), vendedor)
            por_nome.setdefault((nome or "").strip().casefold(), vendedor)
        por_cnpj.pop("", None)
        por_nome.pop("", None)
        for cliente_id, nome, cnpj in connection.execute(text("SELECT id, nome, cnpj FROM clientes")).all():
            vendedor = por_cnpj.get(_so_digitos(cnpj)) or por_nome.get((nome or "").strip().casefold())
            if vendedor:
                connection.execute(
                    text("UPDATE clientes SET vendedor = :vendedor WHERE id = :id"), {"vendedor": vendedor, "id": cliente_id}
                )


def ensure_runtime_migrations(engine: Engine) -> None:
    inspector = inspect(engine)
    clientes_sem_vendedor = inspector.has_table("clientes") and "vendedor" not in {
        column["name"] for column in inspector.get_columns("clientes")
    }
    _repair_timestamp_columns(engine, inspector)
    _add_missing_columns(engine, inspector, "pedidos", PEDIDOS_COLUMNS)
    _add_missing_columns(engine, inspector, "produtos", PRODUTOS_COLUMNS)
    _add_missing_columns(engine, inspector, "usuarios", USUARIOS_COLUMNS)
    _add_missing_columns(engine, inspector, "clientes", CLIENTES_COLUMNS)
    if clientes_sem_vendedor and inspector.has_table("pedidos"):
        _backfill_vendedor_clientes(engine)
    _migrate_status_values(engine, inspector)
    _backfill_pedido_itens(engine, inspector)
    _corrigir_textos_legados(engine, inspector)
    _migrar_faturamento_legado(engine, inspector)
    _atualizar_origem_pre_nfe(engine, inspector)
