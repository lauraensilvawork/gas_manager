
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.main import app
from app.db.session import engine, get_db

from app.models.venda import Venda
from app.models.conta_receber import ContaReceber
from app.models.pagamento import Pagamento

from app.services.financeiro import FinanceiroService
from app.repositories.financeiro import FinanceiroRepository

from app.schemas.venda import VendaCompletaCreate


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
def client(db):

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(
            get_db,
            None
        )


@pytest.fixture
def produto_id(client):
    response = client.post(
        "/produtos",
        json={
            "codigo": f"F{uuid4().hex[:10]}",
            "nome": "Produto teste financeiro",
            "categoria": "GAS",
            "preco_venda": "110.00",
            "preco_vasilhame": "150.00"
        }
    )

    assert response.status_code == 201

    produto_id = response.json()["id"]

    response = client.post(
        "/estoque/inicializar",
        json={
            "produto_id": produto_id,
            "quantidade_cheios": 100,
            "quantidade_vazios": 58
        }
    )

    assert response.status_code == 201

    return produto_id


@pytest.fixture
def cliente_id(client):
    response = client.post(
        "/clientes",
        json={
            "nome": "Cliente teste financeiro",
            "telefone": "62999999999",
            "logradouro": "Rua teste",
            "numero": "100",
            "bairro": "Centro",
            "cidade": "Goiânia",
            "uf": "GO"
        }
    )

    assert response.status_code == 201

    return response.json()["id"]


@pytest.fixture
def vencimento(db):
    hoje = FinanceiroService(db).data_atual()

    return (
        hoje + timedelta(days=10)
    ).isoformat()


def montar_venda(
    produto_id,
    cliente_id=None,
    pagamentos=None,
    vencimento=None
):
    return {
        "cliente_id": cliente_id,
        "itens": [
            {
                "produto_id": produto_id,
                "quantidade": 1,
                "tipo_venda": "COM_TROCA",
                "valor_unitario": "110.00"
            }
        ],
        "pagamentos": pagamentos or [],
        "data_vencimento": vencimento
    }


def pagamento(valor, forma="PIX"):
    return {
        "forma_pagamento": forma,
        "valor": valor
    }


# ==========================================
# TESTES
# ==========================================

def test_venda_a_vista(client, produto_id):
    response = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            pagamentos=[pagamento("110.00")]
        )
    )

    assert response.status_code == 201

    financeiro = response.json()["financeiro"]

    assert financeiro["status"] == "PAGO"
    assert Decimal(financeiro["saldo_pendente"]) == 0


def test_venda_a_prazo(
    client,
    produto_id,
    cliente_id,
    vencimento
):
    response = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            cliente_id=cliente_id,
            vencimento=vencimento
        )
    )

    assert response.status_code == 201

    financeiro = response.json()["financeiro"]

    assert financeiro["status"] == "PENDENTE"

    assert Decimal(
        financeiro["saldo_pendente"]
    ) == Decimal("110.00")


def test_venda_parcial(
    client,
    produto_id,
    cliente_id,
    vencimento
):
    response = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            cliente_id=cliente_id,
            pagamentos=[pagamento("50.00")],
            vencimento=vencimento
        )
    )

    assert response.status_code == 201

    financeiro = response.json()["financeiro"]

    assert (
        financeiro["status"]
        == "PARCIALMENTE_PAGO"
    )

    assert Decimal(
        financeiro["saldo_pendente"]
    ) == Decimal("60.00")


def test_pagamento_multiplo(client, produto_id):
    response = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            pagamentos=[
                pagamento("60.00", "PIX"),
                pagamento("50.00", "DINHEIRO")
            ]
        )
    )

    assert response.status_code == 201

    financeiro = response.json()["financeiro"]

    assert financeiro["status"] == "PAGO"
    assert len(financeiro["pagamentos"]) == 2


def test_pagamento_superior_total(
    client,
    produto_id
):
    response = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            pagamentos=[pagamento("120.00")]
        )
    )

    assert response.status_code == 422

    saldo = client.get(
        f"/estoque/{produto_id}"
    ).json()

    assert saldo["quantidade_cheios"] == 100


def test_venda_fiada_sem_cliente(
    client,
    produto_id,
    vencimento
):
    response = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            vencimento=vencimento
        )
    )

    assert response.status_code == 422


def test_venda_fiada_sem_vencimento(
    client,
    produto_id,
    cliente_id
):
    response = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            cliente_id=cliente_id
        )
    )

    assert response.status_code == 422


def test_recebimento_posterior(
    client,
    produto_id,
    cliente_id,
    vencimento
):
    venda = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            cliente_id=cliente_id,
            vencimento=vencimento
        )
    )

    assert venda.status_code == 201

    conta_id = venda.json()["financeiro"]["id"]

    response = client.post(
        f"/financeiro/contas/{conta_id}/pagamentos",
        json=pagamento("110.00")
    )

    assert response.status_code == 201
    assert response.json()["status"] == "PAGO"


def test_recebimento_superior_saldo(
    client,
    produto_id,
    cliente_id,
    vencimento
):
    venda = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            cliente_id=cliente_id,
            vencimento=vencimento,
            pagamentos=[pagamento("50.00")]
        )
    )

    assert venda.status_code == 201

    conta_id = venda.json()["financeiro"]["id"]

    response = client.post(
        f"/financeiro/contas/{conta_id}/pagamentos",
        json=pagamento("70.00")
    )

    assert response.status_code == 422


def test_pagamento_conta_quitada(
    client,
    produto_id
):
    venda = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            pagamentos=[pagamento("110.00")]
        )
    )

    assert venda.status_code == 201

    conta_id = venda.json()["financeiro"]["id"]

    response = client.post(
        f"/financeiro/contas/{conta_id}/pagamentos",
        json=pagamento("10.00")
    )

    assert response.status_code == 409


def test_conta_vencida(
    client,
    db,
    produto_id,
    cliente_id,
    vencimento,
    monkeypatch
):
    venda = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            cliente_id=cliente_id,
            vencimento=vencimento
        )
    )

    assert venda.status_code == 201

    conta_id = venda.json()["financeiro"]["id"]

    hoje = FinanceiroService(db).data_atual()

    monkeypatch.setattr(
        FinanceiroService,
        "data_atual",
        lambda self: hoje + timedelta(days=11)
    )

    response = client.get(
        f"/financeiro/contas/{conta_id}"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "VENCIDO"


def test_consultar_venda(client, produto_id):
    venda = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            pagamentos=[pagamento("110.00")]
        )
    )

    assert venda.status_code == 201

    venda_id = venda.json()["venda"]["id"]

    response = client.get(
        f"/vendas/{venda_id}"
    )

    assert response.status_code == 200
    assert response.json()["financeiro"]["status"] == "PAGO"


def test_rollback_financeiro(
    client,
    db,
    produto_id,
    monkeypatch
):
    def contar(modelo):
        return db.scalar(
            select(func.count()).select_from(modelo)
        )

    antes = {
        "vendas": contar(Venda),
        "contas": contar(ContaReceber),
        "pagamentos": contar(Pagamento)
    }

    original = FinanceiroRepository.criar_pagamento

    def falha_simulada(self, dados):
        original(self, dados)

        raise RuntimeError(
            "Falha simulada no financeiro."
        )

    monkeypatch.setattr(
        FinanceiroRepository,
        "criar_pagamento",
        falha_simulada
    )

    dados = VendaCompletaCreate(
        **montar_venda(
            produto_id,
            pagamentos=[pagamento("110.00")]
        )
    )

    with pytest.raises(RuntimeError):
        FinanceiroService(db).registrar_venda(
            dados
        )

    assert contar(Venda) == antes["vendas"]

    assert contar(
        ContaReceber
    ) == antes["contas"]

    assert contar(
        Pagamento
    ) == antes["pagamentos"]

    saldo = client.get(
        f"/estoque/{produto_id}"
    ).json()

    assert saldo["quantidade_cheios"] == 100
    assert saldo["quantidade_vazios"] == 58
