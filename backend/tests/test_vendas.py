
from decimal import Decimal
from uuid import uuid4

import pytest

from fastapi import HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.db.session import engine
from app.models.produto import Produto
from app.models.venda import Venda
from app.models.movimentacao_estoque import MovimentacaoEstoque

from app.schemas.estoque import EstoqueInicial
from app.schemas.venda import VendaCreate

from app.services.estoque import EstoqueService
from app.services.venda import VendaService


# ==========================================
# FIXTURES
# ==========================================

@pytest.fixture
def db():
    connection = engine.connect()
    transaction = connection.begin()

    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint"
    )

    try:
        yield session

    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def produto_id(db):
    produto = Produto(
        codigo=f"V{uuid4().hex[:10]}",
        nome="Produto teste vendas",
        categoria="GAS",
        preco_venda=Decimal("110.00"),
        preco_vasilhame=Decimal("150.00"),
        ativo=True
    )

    db.add(produto)
    db.flush()

    produto_id = produto.id

    EstoqueService(db).inicializar(
        EstoqueInicial(
            produto_id=produto_id,
            quantidade_cheios=100,
            quantidade_vazios=58
        )
    )

    return produto_id


# ==========================================
# FUNÇÕES AUXILIARES
# ==========================================

def montar_item(
    produto_id,
    quantidade=1,
    tipo="COM_TROCA",
    valor="110.00",
    vasilhame="0.00"
):
    return {
        "produto_id": produto_id,
        "quantidade": quantidade,
        "tipo_venda": tipo,
        "valor_unitario": valor,
        "valor_vasilhame": vasilhame
    }


def registrar_venda(db, itens):
    try:
        venda = VendaService(db).registrar(
            VendaCreate(itens=itens)
        )

        db.commit()

        return venda

    except Exception:
        db.rollback()
        raise


# ==========================================
# TESTE 1 - VENDA COM TROCA
# ==========================================

def test_venda_com_troca(db, produto_id):
    venda = registrar_venda(
        db,
        [montar_item(produto_id, quantidade=3)]
    )

    assert venda.valor_total == Decimal("330.00")
    assert venda.cliente_id is None
    assert venda.status == "REALIZADA"

    saldo = EstoqueService(db).buscar(produto_id)

    assert saldo["quantidade_cheios"] == 97
    assert saldo["quantidade_vazios"] == 61
    assert saldo["quantidade_total"] == 158


# ==========================================
# TESTE 2 - VENDA SEM TROCA
# ==========================================

def test_venda_sem_troca(db, produto_id):
    venda = registrar_venda(
        db,
        [
            montar_item(
                produto_id,
                quantidade=2,
                tipo="SEM_TROCA",
                vasilhame="150.00"
            )
        ]
    )

    assert venda.valor_total == Decimal("520.00")

    saldo = EstoqueService(db).buscar(produto_id)

    assert saldo["quantidade_cheios"] == 98
    assert saldo["quantidade_vazios"] == 58
    assert saldo["quantidade_total"] == 156


# ==========================================
# TESTE 3 - VENDA COM MULTIPLOS ITENS
# ==========================================

def test_venda_multiplos_itens(db, produto_id):
    venda = registrar_venda(
        db,
        [
            montar_item(
                produto_id,
                quantidade=3
            ),
            montar_item(
                produto_id,
                quantidade=2,
                tipo="SEM_TROCA",
                vasilhame="150.00"
            )
        ]
    )

    assert len(venda.itens) == 2
    assert venda.valor_total == Decimal("850.00")

    saldo = EstoqueService(db).buscar(produto_id)

    assert saldo["quantidade_cheios"] == 95
    assert saldo["quantidade_vazios"] == 61
    assert saldo["quantidade_total"] == 156


# ==========================================
# TESTE 4 - ESTOQUE INSUFICIENTE
# ==========================================

def test_venda_estoque_insuficiente(db, produto_id):
    with pytest.raises(HTTPException) as erro:
        registrar_venda(
            db,
            [montar_item(produto_id, quantidade=101)]
        )

    assert erro.value.status_code == 409

    saldo = EstoqueService(db).buscar(produto_id)

    assert saldo["quantidade_cheios"] == 100
    assert saldo["quantidade_vazios"] == 58


# ==========================================
# TESTE 5 - QUANTIDADE ACUMULADA
# ==========================================

def test_quantidade_acumulada(db, produto_id):
    with pytest.raises(HTTPException) as erro:
        registrar_venda(
            db,
            [
                montar_item(produto_id, quantidade=60),
                montar_item(produto_id, quantidade=50)
            ]
        )

    assert erro.value.status_code == 409

    saldo = EstoqueService(db).buscar(produto_id)

    assert saldo["quantidade_cheios"] == 100


# ==========================================
# TESTE 6 - VINCULO COM A MOVIMENTACAO
# ==========================================

def test_vinculo_movimentacao(db, produto_id):
    venda = registrar_venda(
        db,
        [montar_item(produto_id)]
    )

    item = venda.itens[0]

    movimentacao = db.scalar(
        select(MovimentacaoEstoque).where(
            MovimentacaoEstoque.item_venda_id == item.id
        )
    )

    assert movimentacao is not None
    assert movimentacao.tipo == "VENDA_COM_TROCA"
    assert movimentacao.variacao_cheios == -1
    assert movimentacao.variacao_vazios == 1


# ==========================================
# TESTE 7 - ROLLBACK DA VENDA
# ==========================================

def test_rollback_venda(db, produto_id, monkeypatch):
    service = VendaService(db)

    total_antes = db.scalar(
        select(func.count()).select_from(Venda)
    )

    original = (
        service.estoque_service.registrar_saida_venda
    )

    def falha_simulada(**kwargs):
        original(**kwargs)

        raise RuntimeError(
            "Falha simulada durante a venda."
        )

    monkeypatch.setattr(
        service.estoque_service,
        "registrar_saida_venda",
        falha_simulada
    )

    with pytest.raises(RuntimeError):
        try:
            service.registrar(
                VendaCreate(
                    itens=[montar_item(produto_id)]
                )
            )

        except Exception:
            db.rollback()
            raise

    total_depois = db.scalar(
        select(func.count()).select_from(Venda)
    )

    assert total_depois == total_antes

    saldo = EstoqueService(db).buscar(produto_id)

    assert saldo["quantidade_cheios"] == 100
    assert saldo["quantidade_vazios"] == 58

    historico = db.scalars(
        select(MovimentacaoEstoque).where(
            MovimentacaoEstoque.produto_id == produto_id
        )
    ).all()

    assert len(historico) == 1
    assert historico[0].tipo == "SALDO_INICIAL"
