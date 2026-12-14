from decimal import Decimal
from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.db.session import engine, get_db


@pytest.fixture
def client():

    connection = engine.connect()
    transaction = connection.begin()

    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint"
    )

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    try:

        with TestClient(app) as test_client:
            yield test_client

    finally:

        app.dependency_overrides.pop(get_db, None)

        db.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def produto_id(client):

    response = client.post(
        "/produtos",
        json={
            "codigo": f"E{uuid4().hex[:10]}",
            "nome": "Produto teste estoque",
            "categoria": "GAS",
            "preco_venda": "110.00",
            "preco_vasilhame": "150.00"
        }
    )

    assert response.status_code == 201

    return response.json()["id"]


@pytest.fixture
def estoque_inicial(client, produto_id):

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


def consultar_estoque(client, produto_id):

    response = client.get(
        f"/estoque/{produto_id}"
    )

    assert response.status_code == 200

    return response.json()


def test_estoque_nao_inicializado(client, produto_id):

    estoque = consultar_estoque(client, produto_id)

    assert estoque["inicializado"] is False
    assert estoque["quantidade_total"] == 0


def test_inicializar_estoque(client, estoque_inicial):

    estoque = consultar_estoque(
        client,
        estoque_inicial
    )

    assert estoque["inicializado"] is True
    assert estoque["quantidade_cheios"] == 100
    assert estoque["quantidade_vazios"] == 58
    assert estoque["quantidade_total"] == 158


def test_inicializacao_duplicada(client, estoque_inicial):

    response = client.post(
        "/estoque/inicializar",
        json={
            "produto_id": estoque_inicial,
            "quantidade_cheios": 100,
            "quantidade_vazios": 58
        }
    )

    assert response.status_code == 409


def test_reabastecimento(client, estoque_inicial):

    response = client.post(
        "/estoque/reabastecer",
        json={
            "produto_id": estoque_inicial,
            "quantidade": 30,
            "custo_unitario": "75.00"
        }
    )

    assert response.status_code == 201

    assert Decimal(
        response.json()["custo_total"]
    ) == Decimal("2250.00")

    estoque = consultar_estoque(
        client,
        estoque_inicial
    )

    assert estoque["quantidade_cheios"] == 130
    assert estoque["quantidade_vazios"] == 28
    assert estoque["quantidade_total"] == 158


def test_reabastecimento_insuficiente(
    client,
    estoque_inicial
):

    response = client.post(
        "/estoque/reabastecer",
        json={
            "produto_id": estoque_inicial,
            "quantidade": 100,
            "custo_unitario": "75.00"
        }
    )

    assert response.status_code == 409

    estoque = consultar_estoque(
        client,
        estoque_inicial
    )

    assert estoque["quantidade_cheios"] == 100
    assert estoque["quantidade_vazios"] == 58

    historico = client.get(
        "/estoque/movimentacoes",
        params={"produto_id": estoque_inicial}
    )

    assert len(historico.json()) == 1


@pytest.mark.parametrize(
    "estado,cheios,vazios",
    [
        ("CHEIO", 110, 58),
        ("VAZIO", 100, 68)
    ]
)
def test_adquirir_vasilhame(
    client,
    estoque_inicial,
    estado,
    cheios,
    vazios
):

    response = client.post(
        "/estoque/adquirir",
        json={
            "produto_id": estoque_inicial,
            "quantidade": 10,
            "estado": estado,
            "custo_unitario": "120.00"
        }
    )

    assert response.status_code == 201

    estoque = consultar_estoque(
        client,
        estoque_inicial
    )

    assert estoque["quantidade_cheios"] == cheios
    assert estoque["quantidade_vazios"] == vazios
    assert estoque["quantidade_total"] == 168


@pytest.mark.parametrize(
    "estado,cheios,vazios",
    [
        ("CHEIO", 97, 58),
        ("VAZIO", 100, 55)
    ]
)
def test_retirar_vasilhame(
    client,
    estoque_inicial,
    estado,
    cheios,
    vazios
):

    response = client.post(
        "/estoque/retirar",
        json={
            "produto_id": estoque_inicial,
            "quantidade": 3,
            "estado": estado,
            "observacao": "Vasilhames danificados"
        }
    )

    assert response.status_code == 201

    estoque = consultar_estoque(
        client,
        estoque_inicial
    )

    assert estoque["quantidade_cheios"] == cheios
    assert estoque["quantidade_vazios"] == vazios
    assert estoque["quantidade_total"] == 155


def test_retirada_insuficiente(client, estoque_inicial):

    response = client.post(
        "/estoque/retirar",
        json={
            "produto_id": estoque_inicial,
            "quantidade": 200,
            "estado": "CHEIO",
            "observacao": "Teste de retirada"
        }
    )

    assert response.status_code == 409


def test_ajustar_inventario(client, estoque_inicial):

    response = client.post(
        "/estoque/ajustar",
        json={
            "produto_id": estoque_inicial,
            "quantidade_cheios": 95,
            "quantidade_vazios": 60,
            "observacao": "Contagem física"
        }
    )

    assert response.status_code == 201

    movimentacao = response.json()

    assert movimentacao["variacao_cheios"] == -5
    assert movimentacao["variacao_vazios"] == 2

    estoque = consultar_estoque(
        client,
        estoque_inicial
    )

    assert estoque["quantidade_total"] == 155


def test_ajuste_sem_diferenca(client, estoque_inicial):

    response = client.post(
        "/estoque/ajustar",
        json={
            "produto_id": estoque_inicial,
            "quantidade_cheios": 100,
            "quantidade_vazios": 58,
            "observacao": "Contagem física"
        }
    )

    assert response.status_code == 409


def test_quantidade_negativa(client, estoque_inicial):

    response = client.post(
        "/estoque/reabastecer",
        json={
            "produto_id": estoque_inicial,
            "quantidade": -10,
            "custo_unitario": "75.00"
        }
    )

    assert response.status_code == 422


def test_custo_negativo(client, estoque_inicial):

    response = client.post(
        "/estoque/reabastecer",
        json={
            "produto_id": estoque_inicial,
            "quantidade": 10,
            "custo_unitario": "-75.00"
        }
    )

    assert response.status_code == 422


def test_movimentacao_sem_inicializacao(client, produto_id):

    response = client.post(
        "/estoque/reabastecer",
        json={
            "produto_id": produto_id,
            "quantidade": 10,
            "custo_unitario": "75.00"
        }
    )

    assert response.status_code == 409


def test_historico_movimentacoes(client, estoque_inicial):

    response = client.get(
        "/estoque/movimentacoes",
        params={
            "produto_id": estoque_inicial
        }
    )

    assert response.status_code == 200

    movimentacoes = response.json()

    assert len(movimentacoes) == 1
    assert movimentacoes[0]["tipo"] == "SALDO_INICIAL"


def test_produto_inexistente(client):

    response = client.get(
        "/estoque/2147483647"
    )

    assert response.status_code == 404


def test_produto_inativo(client, produto_id):

    response = client.patch(
        f"/produtos/{produto_id}/inativar"
    )

    assert response.status_code == 200

    response = client.post(
        "/estoque/inicializar",
        json={
            "produto_id": produto_id,
            "quantidade_cheios": 100,
            "quantidade_vazios": 58
        }
    )

    assert response.status_code == 409