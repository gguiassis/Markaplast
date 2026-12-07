from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.carga import Carga
from app.models.cliente import Cliente
from app.models.demo_seed import DemoSeedRun
from app.models.meta import Meta
from app.models.nota_fiscal import NotaFiscalDraft
from app.models.pedido import FUSO_BRASIL, Pedido, PedidoItem, hoje_brasil
from app.models.pedido_historico import PedidoHistorico
from app.models.preco_cliente import PrecoCliente
from app.models.produto import MovimentoEstoque, Produto
from app.services.estoque import registrar_movimento
from app.services.fiscal import montar_payload_nfe
from app.services.historico import registrar_historico
from app.services.seed import PRODUTOS_INICIAIS


DEMO_SEED_KEY = "markaplast-demo-v1"
DEMO_TAG = "[DEMO:MARKAPLAST:v1]"
_TABELAS_DE_NEGOCIO = (Cliente, Pedido, PedidoHistorico, MovimentoEstoque, Carga, NotaFiscalDraft, Meta, PrecoCliente)

CLIENTES_DEMO = {
    "quimica": {
        "nome": "Química Alfa Ltda",
        "cnpj": "00.000.001/0001-36",
        "contato": "Equipe Comercial",
        "telefone": "(41) 0000-0001",
        "email": "compras@quimica-alfa.example",
        "cep": "80000-000",
        "logradouro": "Rua das Embalagens",
        "numero": "100",
        "bairro": "Distrito Industrial",
        "cidade": "Curitiba",
        "uf": "PR",
        "vendedor": "Bruno",
        "condicaoPagamento": "Boleto 28 dias",
    },
    "agro": {
        "nome": "Agro Beta Distribuidora",
        "cnpj": "00.000.002/0001-80",
        "contato": "Setor de Suprimentos",
        "telefone": "(45) 0000-0002",
        "email": "compras@agro-beta.example",
        "cep": "85800-000",
        "logradouro": "Avenida dos Insumos",
        "numero": "200",
        "bairro": "Parque Industrial",
        "cidade": "Cascavel",
        "uf": "PR",
        "vendedor": "Carla",
        "condicaoPagamento": "Boleto 21 dias",
    },
    "limpeza": {
        "nome": "Limpeza Gama Comércio",
        "cnpj": "00.000.003/0001-25",
        "contato": "Equipe de Compras",
        "telefone": "(47) 0000-0003",
        "email": "compras@limpeza-gama.example",
        "cep": "89200-000",
        "logradouro": "Rua dos Polímeros",
        "numero": "300",
        "bairro": "Distrito Industrial Norte",
        "cidade": "Joinville",
        "uf": "SC",
        "vendedor": "Diego",
        "condicaoPagamento": "Boleto 30 dias",
    },
    "tintas": {
        "nome": "Tintas Delta Indústria",
        "cnpj": "00.000.004/0001-70",
        "contato": "Planejamento de Materiais",
        "telefone": "(43) 0000-0004",
        "email": "suprimentos@tintas-delta.example",
        "cep": "86000-000",
        "logradouro": "Avenida da Produção",
        "numero": "400",
        "bairro": "Parque Fabril",
        "cidade": "Londrina",
        "uf": "PR",
        "vendedor": "Bruno",
        "condicaoPagamento": "Boleto 28 dias",
    },
    "saneantes": {
        "nome": "Saneantes Épsilon Ltda",
        "cnpj": "00.000.005/0001-14",
        "contato": "Setor de Compras",
        "telefone": "(44) 0000-0005",
        "email": "compras@saneantes-epsilon.example",
        "cep": "87000-000",
        "logradouro": "Rua da Indústria",
        "numero": "500",
        "bairro": "Zona Industrial",
        "cidade": "Maringá",
        "uf": "PR",
        "vendedor": "Carla",
        "condicaoPagamento": "Boleto 21 dias",
    },
    "laticinios": {
        "nome": "Laticínios Zeta",
        "cnpj": "00.000.006/0001-69",
        "contato": "Área de Suprimentos",
        "telefone": "(42) 0000-0006",
        "email": "compras@laticinios-zeta.example",
        "cep": "84000-000",
        "logradouro": "Rua do Envase",
        "numero": "600",
        "bairro": "Distrito Industrial",
        "cidade": "Ponta Grossa",
        "uf": "PR",
        "vendedor": "Diego",
        "condicaoPagamento": "Boleto 30 dias",
    },
}

PRECO_BASE = {
    "1L sem alça": "5.65",
    "1L redondo": "2.13",
    "1L oval": "2.35",
    "1L agro": "4.22",
    "1L dosador": "4.40",
    "2L redondo": "3.25",
    "2L quadrado": "3.60",
    "3L": "4.97",
    "5L M2": "7.596",
    "5L M4": "7.91",
    "5L M6": "5.00",
    "5L M8": "6.85",
    "20L": "1.60",
    "25L": "7.20",
    "Pote de soda 300g": "1.35",
    "Pote de soda 500g": "1.70",
    "Pote de soda 1kg": "2.90",
    "Pote normal 500g": "1.55",
}

ESTOQUE_INICIAL = {
    "1L sem alça": 5000,
    "1L redondo": 7200,
    "1L oval": 12000,
    "1L agro": 12000,
    "1L dosador": 5000,
    "2L redondo": 2100,
    "2L quadrado": 3600,
    "3L": 6000,
    "5L M2": 8000,
    "5L M4": 5000,
    "5L M6": 4000,
    "5L M8": 2800,
    "20L": 8000,
    "25L": 2400,
    "Pote de soda 300g": 1000,
    "Pote de soda 500g": 2500,
    "Pote de soda 1kg": 1800,
    "Pote normal 500g": 1800,
}

ESTOQUE_MINIMO = {
    "1L sem alça": 1000,
    "1L redondo": 1500,
    "1L oval": 1200,
    "1L agro": 2000,
    "1L dosador": 1000,
    "2L redondo": 2500,
    "2L quadrado": 800,
    "3L": 1200,
    "5L M2": 1000,
    "5L M4": 900,
    "5L M6": 800,
    "5L M8": 1000,
    "20L": 1500,
    "25L": 1000,
    "Pote de soda 300g": 1200,
    "Pote de soda 500g": 800,
    "Pote de soda 1kg": 600,
    "Pote normal 500g": 500,
}

PEDIDOS_ABERTOS = [
    {
        "cliente": "quimica",
        "status": "Novo pedido",
        "vendedor": "Bruno",
        "items": [("1L agro", "Branco", "Rosca", 3000, "4.22")],
        "tipoFrete": "FOB",
        "tipoEntrega": "Retirada na empresa",
        "pagamento": "Boleto 28 dias",
        "pcpPrevisaoProducao": "A programar",
        "pcpPrevisaoPronto": "A programar",
    },
    {
        "cliente": "agro",
        "status": "A produzir",
        "vendedor": "Carla",
        "items": [
            ("1L dosador", "Natural", "Dosadora", 1500, "4.40"),
            ("1L oval", "Azul", "Rosca", 800, "3.475"),
        ],
        "tipoFrete": "CIF",
        "tipoEntrega": "Entrega CIF",
        "pagamento": "Boleto 21 dias",
        "pcpPrevisaoProducao": "Próximo turno",
        "pcpPrevisaoPronto": "Em planejamento",
    },
    {
        "cliente": "limpeza",
        "status": "Em produção",
        "vendedor": "Diego",
        "items": [("1L redondo", "Branco", "Rosca", 5000, "2.13")],
        "tipoFrete": "CIF",
        "tipoEntrega": "Entrega CIF",
        "pagamento": "Boleto 30 dias",
        "pcpPrevisaoProducao": "Em produção",
        "pcpPrevisaoPronto": "Próximos dias",
        "pcpQuantidadeProduzida": 3200,
        "pcpObservacoes": "Lote demonstrativo; 64% da quantidade concluída.",
    },
    {
        "cliente": "tintas",
        "status": "Em produção",
        "vendedor": "Bruno",
        "items": [("1L agro", "Preto", "Rosca", 2500, "4.22")],
        "tipoFrete": "CIF",
        "tipoEntrega": "Entrega CIF",
        "pagamento": "Boleto 28 dias",
        "pcpPrevisaoProducao": "Em produção",
        "pcpPrevisaoPronto": "Próximos dias",
        "pcpQuantidadeProduzida": 900,
        "pcpObservacoes": "Lote demonstrativo; 36% da quantidade concluída.",
    },
    {
        "cliente": "saneantes",
        "status": "Prontos",
        "vendedor": "Carla",
        "items": [("1L sem alça", "Natural", "Rosca", 1200, "5.65")],
        "tipoFrete": "FOB",
        "tipoEntrega": "Retirada na empresa",
        "pagamento": "Boleto 21 dias",
        "pcpPrevisaoProducao": "Concluída",
        "pcpPrevisaoPronto": "Pronto",
        "pcpQuantidadeProduzida": 1200,
    },
    {
        "cliente": "laticinios",
        "status": "Pronto para retirada",
        "vendedor": "Diego",
        "items": [("20L", "Branco", "Rosca", 4000, "1.60")],
        "tipoFrete": "FOB",
        "tipoEntrega": "Retirada na empresa",
        "detalheFOB": "Retirada na fábrica",
        "pagamento": "Boleto 30 dias",
        "pcpPrevisaoProducao": "Concluída",
        "pcpPrevisaoPronto": "Pronto",
        "pcpQuantidadeProduzida": 4000,
    },
    {
        "cliente": "quimica",
        "status": "Pronto para o envio",
        "vendedor": "Bruno",
        "items": [("1L oval", "Verde", "Rosca", 6000, "2.35")],
        "tipoFrete": "CIF",
        "tipoEntrega": "Entrega CIF",
        "transporte": "Transportadora demonstrativa",
        "pagamento": "Boleto 28 dias",
        "pcpPrevisaoProducao": "Concluída",
        "pcpPrevisaoPronto": "Pronto",
        "pcpQuantidadeProduzida": 6000,
    },
]

PEDIDOS_FATURADOS = [
    {
        "cliente": "tintas",
        "vendedor": "Bruno",
        "items": [("5L M2", "Natural", "Rosca", 5000, "7.596")],
        "total": "37980.00",
        "statusFinanceiro": "Pago",
        "tipoFrete": "CIF",
        "tipoEntrega": "Entrega CIF",
        "pagamento": "Boleto 28 dias",
    },
    {
        "cliente": "saneantes",
        "vendedor": "Carla",
        "items": [("5L M4", "Branco", "Rosca", 2500, "7.91")],
        "total": "19775.00",
        "statusFinanceiro": "Pago",
        "tipoFrete": "CIF",
        "tipoEntrega": "Entrega CIF",
        "pagamento": "Boleto 21 dias",
    },
    {
        "cliente": "agro",
        "vendedor": "Carla",
        "items": [("5L M6", "Verde", "Rosca", 2000, "5.00")],
        "total": "10000.00",
        "statusFinanceiro": "Pago",
        "tipoFrete": "FOB",
        "tipoEntrega": "Retirada na empresa",
        "pagamento": "Boleto 21 dias",
    },
    {
        "cliente": "limpeza",
        "vendedor": "Diego",
        "items": [("3L", "Branco", "Rosca", 3000, "4.97")],
        "total": "14910.00",
        "statusFinanceiro": "Aguardando pagamento",
        "tipoFrete": "CIF",
        "tipoEntrega": "Entrega CIF",
        "pagamento": "Boleto 30 dias",
    },
]

PEDIDO_CANCELADO = {
    "cliente": "agro",
    "vendedor": "Carla",
    "items": [("2L quadrado", "Amarelo", "Rosca", 700, "3.60")],
}

METAS_DEMO = [
    ("empresa", "", "mensal", "150000.00"),
    ("empresa", "", "trimestral", "420000.00"),
    ("vendedor", "Bruno", "mensal", "60000.00"),
    ("vendedor", "Carla", "mensal", "50000.00"),
    ("vendedor", "Diego", "mensal", "40000.00"),
]
CHAVES_METAS_DEMO = {(escopo, vendedor, periodo) for escopo, vendedor, periodo, _ in METAS_DEMO}


def _data_mes_corrente(hoje: date, dias_antes: int) -> date:
    return hoje.replace(day=max(1, hoje.day - dias_antes))


def _horario(data: date, hora: int) -> datetime:
    return datetime.combine(data, time(hour=hora), tzinfo=FUSO_BRASIL)


def _contagem(db: Session, modelo) -> int:
    return int(db.scalar(select(func.count()).select_from(modelo)) or 0)


def _validar_banco_vazio(db: Session) -> None:
    ocupadas = [modelo.__tablename__ for modelo in _TABELAS_DE_NEGOCIO if _contagem(db, modelo)]
    if ocupadas:
        raise RuntimeError(
            "A carga demonstrativa só pode ser aplicada a um banco sem dados comerciais. "
            f"Tabelas com registros: {', '.join(ocupadas)}."
        )
    produtos = db.scalars(select(Produto)).all()
    nomes = {produto.nome for produto in produtos}
    if nomes - set(PRODUTOS_INICIAIS):
        raise RuntimeError("A carga demonstrativa não altera um catálogo que contenha SKUs personalizados.")
    if any(
        int(produto.estoqueAtual or 0)
        or int(produto.estoqueReservado or 0)
        or int(produto.estoqueMinimo or 0)
        or Decimal(produto.precoBase or 0)
        or Decimal(produto.valorTampaPadrao or 0)
        for produto in produtos
    ):
        raise RuntimeError("A carga demonstrativa não altera preços ou saldos de estoque já preenchidos.")


def _produto_por_nome(db: Session, nome: str) -> Produto:
    produto = db.scalars(select(Produto).where(Produto.nome == nome)).first()
    if not produto:
        raise RuntimeError(f"Produto do catálogo inicial não encontrado: {nome}")
    return produto


def _registrar_movimento_demo(
    db: Session,
    produto: Produto,
    tipo: str,
    quantidade: int,
    data: date,
    pedido_id: int | None = None,
    descricao: str = "",
) -> None:
    movimento = registrar_movimento(
        db,
        produto,
        tipo,
        quantidade,
        pedido_id=pedido_id,
        observacao=f"{DEMO_TAG} {descricao}".strip(),
    )
    movimento.createdAt = _horario(data, 9)


def _quantidades_por_item(items: list[dict]) -> dict[str, int]:
    quantidades: dict[str, int] = {}
    for item in items:
        quantidades[item["produto"]] = quantidades.get(item["produto"], 0) + int(item["quantidade"])
    return quantidades


def _adicionar_movimentos_pedido(
    db: Session,
    pedido: Pedido,
    modo: str,
    data: date,
) -> None:
    for nome, quantidade in _quantidades_por_item(
        [
            {"produto": item.produto, "quantidade": item.quantidade}
            for item in pedido.itens
        ]
    ).items():
        produto = _produto_por_nome(db, nome)
        _registrar_movimento_demo(
            db, produto, "Reserva", quantidade, data, pedido.id, f"Reserva do pedido demonstrativo #{pedido.id}."
        )
        if modo == "faturado":
            _registrar_movimento_demo(
                db, produto, "Baixa reserva", quantidade, data, pedido.id, f"Baixa de estoque da nota demonstrativa #{pedido.id}."
            )
        elif modo == "cancelado":
            _registrar_movimento_demo(
                db, produto, "Liberacao", quantidade, data, pedido.id, f"Liberação do pedido demonstrativo cancelado #{pedido.id}."
            )


def _registrar_historico_status(
    db: Session,
    pedido: Pedido,
    caminho: list[str],
    limite_data: date,
) -> None:
    data_criacao = pedido.data
    historico = registrar_historico(
        db,
        pedido.id,
        "Criação",
        para_valor=caminho[0],
        usuario="Demonstração",
        observacao=f"{DEMO_TAG} Registro fictício de apresentação.",
    )
    historico.createdAt = _horario(data_criacao, 9)
    for indice, status in enumerate(caminho[1:], start=1):
        data_evento = min(data_criacao + timedelta(days=indice), limite_data)
        evento = registrar_historico(
            db,
            pedido.id,
            "Status",
            caminho[indice - 1],
            status,
            usuario="Demonstração",
            observacao=f"{DEMO_TAG} Etapa simulada para apresentação.",
        )
        evento.createdAt = _horario(data_evento, min(9 + indice, 18))


def _criar_pedido(
    db: Session,
    cliente: Cliente,
    definicao: dict,
    data_pedido: date,
    caminho_status: list[str],
    data_emissao: date | None = None,
    numero_nota: str = "",
) -> Pedido:
    itens = [
        {
            "produto": produto,
            "cor": cor,
            "tampa": tampa,
            "quantidade": quantidade,
            "valor": Decimal(valor),
            "valorTampa": Decimal("0"),
        }
        for produto, cor, tampa, quantidade, valor in definicao["items"]
    ]
    if "total" in definicao:
        total_calculado = sum(
            (item["valor"] + item["valorTampa"]) * item["quantidade"]
            for item in itens
        )
        if total_calculado != Decimal(definicao["total"]):
            raise RuntimeError(f"Total demonstrativo inconsistente para {cliente.nome}.")
    primeiro = itens[0]
    status = caminho_status[-1]
    pedido = Pedido(
        data=data_pedido,
        dataEmissao=data_emissao,
        numeroNota=numero_nota,
        cliente=cliente.nome,
        cnpj=cliente.cnpj,
        cep=cliente.cep,
        logradouro=cliente.logradouro,
        numero=cliente.numero,
        bairro=cliente.bairro,
        cidade=cliente.cidade,
        uf=cliente.uf,
        produto=primeiro["produto"],
        tampa=primeiro["tampa"],
        cor=primeiro["cor"],
        quantidade=primeiro["quantidade"],
        valor=primeiro["valor"],
        valorTampa=primeiro["valorTampa"],
        pagamento=definicao.get("pagamento", cliente.condicaoPagamento),
        vendedor=definicao["vendedor"],
        transporte=definicao.get("transporte", ""),
        tipoFrete=definicao.get("tipoFrete", "FOB"),
        detalheFOB=definicao.get("detalheFOB", ""),
        faturamento="NF Markaplast",
        tipoEntrega=definicao.get("tipoEntrega", "Retirada na empresa"),
        observacoes=f"{DEMO_TAG} Dados fictícios de demonstração; sem validade comercial ou fiscal.",
        pcpPrevisaoProducao=definicao.get("pcpPrevisaoProducao", ""),
        pcpPrevisaoPronto=definicao.get("pcpPrevisaoPronto", ""),
        pcpQuantidadeProduzida=definicao.get("pcpQuantidadeProduzida", 0),
        pcpObservacoes=definicao.get("pcpObservacoes", ""),
        status=status,
        statusFinanceiro=definicao.get("statusFinanceiro", "Aguardando pagamento"),
        createdAt=_horario(data_pedido, 8),
    )
    db.add(pedido)
    db.flush()
    pedido.itens = [PedidoItem(ordem=indice, **item) for indice, item in enumerate(itens)]
    db.flush()
    _registrar_historico_status(db, pedido, caminho_status, data_emissao or data_pedido)
    if data_emissao and status == "Nota emitida":
        evento = registrar_historico(
            db,
            pedido.id,
            "Número da nota",
            para_valor=numero_nota,
            usuario="Faturamento",
            observacao=f"{DEMO_TAG} Número demonstrativo sem validade fiscal.",
        )
        evento.createdAt = _horario(data_emissao, 10)
        if pedido.statusFinanceiro == "Pago":
            pagamento = registrar_historico(
                db,
                pedido.id,
                "Financeiro",
                "Aguardando pagamento",
                "Pago",
                usuario="Financeiro",
                observacao=f"{DEMO_TAG} Pagamento fictício registrado para demonstração.",
            )
            pagamento.createdAt = _horario(data_emissao, 12)
    return pedido


def _preencher_demo(db: Session) -> None:
    hoje = hoje_brasil()
    produtos = {produto.nome: produto for produto in db.scalars(select(Produto)).all()}
    if set(PRODUTOS_INICIAIS) - set(produtos):
        raise RuntimeError("Execute seed_produtos antes de carregar os dados de demonstração.")

    for nome in PRODUTOS_INICIAIS:
        produto = produtos[nome]
        produto.precoBase = Decimal(PRECO_BASE[nome])
        produto.valorTampaPadrao = Decimal("0")
        produto.estoqueAtual = 0
        produto.estoqueReservado = 0
        produto.estoqueMinimo = ESTOQUE_MINIMO[nome]
        _registrar_movimento_demo(
            db,
            produto,
            "Entrada",
            ESTOQUE_INICIAL[nome],
            hoje - timedelta(days=180),
            descricao="Saldo inicial fictício de demonstração; não representa estoque real.",
        )

    clientes: dict[str, Cliente] = {}
    for chave, dados in CLIENTES_DEMO.items():
        cliente = Cliente(
            **dados,
            observacoes=f"{DEMO_TAG} Cadastro fictício; CNPJ, contato e endereço sem validade fiscal ou comercial.",
        )
        db.add(cliente)
        clientes[chave] = cliente
    db.flush()

    pedidos_por_chave: dict[str, Pedido] = {}
    for indice, definicao in enumerate(PEDIDOS_ABERTOS):
        dias_antes = len(PEDIDOS_ABERTOS) - indice - 1
        data_pedido = _data_mes_corrente(hoje, dias_antes)
        caminho = {
            "Novo pedido": ["Novo pedido"],
            "A produzir": ["Novo pedido", "A produzir"],
            "Em produção": ["Novo pedido", "A produzir", "Em produção"],
            "Prontos": ["Novo pedido", "A produzir", "Em produção", "Prontos"],
            "Pronto para retirada": ["Novo pedido", "A produzir", "Em produção", "Prontos", "Pronto para retirada"],
            "Pronto para o envio": ["Novo pedido", "A produzir", "Em produção", "Prontos", "Pronto para o envio"],
        }[definicao["status"]]
        pedido = _criar_pedido(db, clientes[definicao["cliente"]], definicao, data_pedido, caminho)
        pedidos_por_chave[f"aberto-{indice + 1}"] = pedido
        _adicionar_movimentos_pedido(db, pedido, "reservado", data_pedido)

    for indice, definicao in enumerate(PEDIDOS_FATURADOS):
        data_emissao = _data_mes_corrente(hoje, indice)
        data_pedido = _data_mes_corrente(hoje, indice + 3)
        caminho = [
            "Novo pedido",
            "A produzir",
            "Em produção",
            "Prontos",
            definicao["tipoEntrega"] == "Retirada na empresa" and "Pronto para retirada" or "Pronto para o envio",
            "Nota emitida",
        ]
        numero_nota = f"DEMO-{hoje.year}-{indice + 1:04d}"
        pedido = _criar_pedido(
            db,
            clientes[definicao["cliente"]],
            definicao,
            data_pedido,
            caminho,
            data_emissao=data_emissao,
            numero_nota=numero_nota,
        )
        pedidos_por_chave[f"faturado-{indice + 1}"] = pedido
        _adicionar_movimentos_pedido(db, pedido, "faturado", data_emissao)

    pedido_cancelado_data = hoje - timedelta(days=90)
    cancelado_def = {
        **PEDIDO_CANCELADO,
        "statusFinanceiro": "Aguardando pagamento",
        "tipoFrete": "FOB",
        "tipoEntrega": "Retirada na empresa",
        "pagamento": "Boleto 21 dias",
    }
    pedido_cancelado = _criar_pedido(
        db,
        clientes[PEDIDO_CANCELADO["cliente"]],
        cancelado_def,
        pedido_cancelado_data,
        ["Novo pedido", "Cancelado"],
    )
    pedidos_por_chave["cancelado"] = pedido_cancelado
    _adicionar_movimentos_pedido(db, pedido_cancelado, "cancelado", pedido_cancelado_data)

    pedido_retirada = pedidos_por_chave["aberto-6"]
    pedido_envio = pedidos_por_chave["aberto-7"]
    carga = Carga(
        regiao="Curitiba e Região Metropolitana",
        motorista="Motorista Demo",
        placa="ABC1D23",
        statusDestino="Pronto para o envio",
        data=pedido_envio.data,
        pedidos=[pedido_envio],
    )
    db.add(carga)
    evento_carga = registrar_historico(
        db,
        pedido_envio.id,
        "Logística",
        para_valor="Carga Curitiba e Região Metropolitana",
        usuario="Logística",
        observacao=f"{DEMO_TAG} Carga de demonstração.",
    )
    evento_carga.createdAt = _horario(pedido_envio.data, 15)

    for pedido in (pedido_retirada, pedido_envio):
        nota = NotaFiscalDraft(
            pedidoId=pedido.id,
            referencia=f"DEMO-PED-{pedido.id}",
            provedor="Demonstração",
            ambiente="homologacao",
            status="Rascunho fiscal pronto",
            payload={
                **montar_payload_nfe(pedido),
                "demonstracao": True,
                "aviso": "Dados fictícios; pré-NF-e sem validade fiscal e não enviada ao provedor.",
            },
        )
        db.add(nota)

    precos_adicionados: set[tuple[int, int]] = set()
    for pedido in pedidos_por_chave.values():
        cliente = next(cliente for cliente in clientes.values() if cliente.nome == pedido.cliente)
        for item in pedido.itens:
            produto = produtos[item.produto]
            chave = (cliente.id, produto.id)
            if chave in precos_adicionados:
                continue
            db.add(
                PrecoCliente(
                    clienteId=cliente.id,
                    produtoId=produto.id,
                    valor=item.valor,
                    valorTampa=item.valorTampa,
                )
            )
            precos_adicionados.add(chave)

    for escopo, vendedor, periodo, valor in METAS_DEMO:
        db.add(Meta(escopo=escopo, vendedor=vendedor, periodo=periodo, valor=Decimal(valor)))

def seed_demo_data(db: Session) -> bool:
    if db.get(DemoSeedRun, DEMO_SEED_KEY):
        return False
    try:
        db.add(DemoSeedRun(key=DEMO_SEED_KEY))
        db.flush()
        _validar_banco_vazio(db)
        _preencher_demo(db)
        db.commit()
        return True
    except IntegrityError:
        db.rollback()
        if db.get(DemoSeedRun, DEMO_SEED_KEY):
            return False
        raise
    except Exception:
        db.rollback()
        raise


def _validar_reinicio_seguro(db: Session) -> tuple[list[Pedido], list[Cliente]]:
    pedidos = db.scalars(select(Pedido).options(selectinload(Pedido.itens))).all()
    clientes = db.scalars(select(Cliente)).all()
    ids_pedidos = {pedido.id for pedido in pedidos}
    ids_clientes = {cliente.id for cliente in clientes}
    if any(not (pedido.observacoes or "").startswith(DEMO_TAG) for pedido in pedidos):
        raise RuntimeError("Restauração recusada: há pedidos fora da carga demonstrativa.")
    if any(not (cliente.observacoes or "").startswith(DEMO_TAG) for cliente in clientes):
        raise RuntimeError("Restauração recusada: há clientes fora da carga demonstrativa.")
    if any(movimento.pedidoId not in ids_pedidos and not movimento.observacao.startswith(DEMO_TAG)
           for movimento in db.scalars(select(MovimentoEstoque)).all()):
        raise RuntimeError("Restauração recusada: há movimentações de estoque fora da carga demonstrativa.")
    if any(historico.pedidoId not in ids_pedidos for historico in db.scalars(select(PedidoHistorico)).all()):
        raise RuntimeError("Restauração recusada: há histórico fora da carga demonstrativa.")
    if any(nota.pedidoId not in ids_pedidos for nota in db.scalars(select(NotaFiscalDraft)).all()):
        raise RuntimeError("Restauração recusada: há notas fiscais fora da carga demonstrativa.")
    if any(preco.clienteId not in ids_clientes for preco in db.scalars(select(PrecoCliente)).all()):
        raise RuntimeError("Restauração recusada: há preços associados a clientes fora da carga demonstrativa.")
    if any(carga.pedidos and any(pedido.id not in ids_pedidos for pedido in carga.pedidos)
           for carga in db.scalars(select(Carga).options(selectinload(Carga.pedidos))).all()):
        raise RuntimeError("Restauração recusada: há cargas associadas a pedidos fora da carga demonstrativa.")
    if any(
        (meta.escopo, meta.vendedor, meta.periodo) not in CHAVES_METAS_DEMO
        for meta in db.scalars(select(Meta)).all()
    ):
        raise RuntimeError("Restauração recusada: há metas fora da carga demonstrativa.")
    if any(produto.nome not in PRODUTOS_INICIAIS for produto in db.scalars(select(Produto)).all()):
        raise RuntimeError("Restauração recusada: há SKUs personalizados no catálogo.")
    return pedidos, clientes


def restore_demo_data(db: Session) -> bool:
    if not db.get(DemoSeedRun, DEMO_SEED_KEY):
        return seed_demo_data(db)
    try:
        pedidos, clientes = _validar_reinicio_seguro(db)
        ids_pedidos = {pedido.id for pedido in pedidos}
        ids_clientes = {cliente.id for cliente in clientes}

        for carga in db.scalars(select(Carga).options(selectinload(Carga.pedidos))).all():
            carga.pedidos.clear()
            db.delete(carga)
        for nota in db.scalars(select(NotaFiscalDraft).where(NotaFiscalDraft.pedidoId.in_(ids_pedidos))).all():
            db.delete(nota)
        for historico in db.scalars(select(PedidoHistorico).where(PedidoHistorico.pedidoId.in_(ids_pedidos))).all():
            db.delete(historico)
        for movimento in db.scalars(select(MovimentoEstoque)).all():
            if movimento.pedidoId in ids_pedidos or movimento.observacao.startswith(DEMO_TAG):
                db.delete(movimento)
        for preco in db.scalars(select(PrecoCliente).where(PrecoCliente.clienteId.in_(ids_clientes))).all():
            db.delete(preco)
        for pedido in pedidos:
            db.delete(pedido)
        for cliente in clientes:
            db.delete(cliente)
        for meta in db.scalars(select(Meta)).all():
            db.delete(meta)
        for produto in db.scalars(select(Produto)).all():
            produto.precoBase = Decimal("0")
            produto.valorTampaPadrao = Decimal("0")
            produto.estoqueAtual = 0
            produto.estoqueReservado = 0
            produto.estoqueMinimo = 0
        db.flush()
        _preencher_demo(db)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
