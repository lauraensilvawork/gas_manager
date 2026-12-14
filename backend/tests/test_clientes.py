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

        app.dependency_overrides.pop(
            get_db,
            None
        )

        db.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def dados_cliente():

    return {
        "nome": f"Cliente teste {uuid4().hex[:8]}",
        "telefone": "(62) 99999-9999",
        "cpf": None,
        "cep": "74000-000",
        "logradouro": "Rua de teste",
        "numero": "100",
        "bairro": "Centro",
        "cidade": "Goiânia",
        "uf": "go"
    }


def gerar_cpf_teste():

    base = str(uuid4().int % 10**9).zfill(9)

    if len(set(base)) == 1:
        base = base[:8] + str(
            (int(base[-1]) + 1) % 10
        )

    for posicao in (9, 10):

        soma = sum(
            int(base[i]) * (posicao + 1 - i)
            for i in range(posicao)
        )

        digito = (soma * 10) % 11

        base += str(
            0 if digito == 10 else digito
        )

    return base


def test_criar_cliente(client, dados_cliente):

    response = client.post(
        "/clientes",
        json=dados_cliente
    )

    assert response.status_code == 201

    dados = response.json()

    assert dados["nome"] == dados_cliente["nome"]
    assert dados["telefone"] == "62999999999"
    assert dados["cep"] == "74000000"
    assert dados["uf"] == "GO"
    assert dados["ativo"] is True


def test_cpf_opcional(client, dados_cliente):

    response = client.post(
        "/clientes",
        json=dados_cliente
    )

    assert response.status_code == 201
    assert response.json()["cpf"] is None


def test_cpf_valido(client, dados_cliente):

    dados_cliente["cpf"] = gerar_cpf_teste()

    response = client.post(
        "/clientes",
        json=dados_cliente
    )

    assert response.status_code == 201
    assert response.json()["cpf"] == dados_cliente["cpf"]


def test_cpf_invalido(client, dados_cliente):

    dados_cliente["cpf"] = "111.111.111-11"

    response = client.post(
        "/clientes",
        json=dados_cliente
    )

    assert response.status_code == 422


def test_cpf_duplicado(client, dados_cliente):

    dados_cliente["cpf"] = gerar_cpf_teste()

    primeira = client.post(
        "/clientes",
        json=dados_cliente
    )

    assert primeira.status_code == 201

    response = client.post(
        "/clientes",
        json=dados_cliente
    )

    assert response.status_code == 409


def test_telefone_invalido(client, dados_cliente):

    dados_cliente["telefone"] = "123"

    response = client.post(
        "/clientes",
        json=dados_cliente
    )

    assert response.status_code == 422


def test_cep_invalido(client, dados_cliente):

    dados_cliente["cep"] = "123"

    response = client.post(
        "/clientes",
        json=dados_cliente
    )

    assert response.status_code == 422


def test_uf_invalida(client, dados_cliente):

    dados_cliente["uf"] = "XX"

    response = client.post(
        "/clientes",
        json=dados_cliente
    )

    assert response.status_code == 422


def test_buscar_cliente(client, dados_cliente):

    criado = client.post(
        "/clientes",
        json=dados_cliente
    ).json()

    response = client.get(
        f"/clientes/{criado['id']}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == criado["id"]


def test_pesquisar_cliente(client, dados_cliente):

    criado = client.post(
        "/clientes",
        json=dados_cliente
    ).json()

    response = client.get(
        "/clientes",
        params={"busca": dados_cliente["nome"]}
    )

    assert response.status_code == 200

    assert any(
        cliente["id"] == criado["id"]
        for cliente in response.json()
    )


def test_atualizar_cliente(client, dados_cliente):

    criado = client.post(
        "/clientes",
        json=dados_cliente
    ).json()

    response = client.patch(
        f"/clientes/{criado['id']}",
        json={"numero": "250"}
    )

    assert response.status_code == 200
    assert response.json()["numero"] == "250"
    assert response.json()["nome"] == criado["nome"]


def test_nome_nulo(client, dados_cliente):

    criado = client.post(
        "/clientes",
        json=dados_cliente
    ).json()

    response = client.patch(
        f"/clientes/{criado['id']}",
        json={"nome": None}
    )

    assert response.status_code == 422


def test_remover_cpf(client, dados_cliente):

    dados_cliente["cpf"] = gerar_cpf_teste()

    criado = client.post(
        "/clientes",
        json=dados_cliente
    ).json()

    response = client.patch(
        f"/clientes/{criado['id']}",
        json={"cpf": None}
    )

    assert response.status_code == 200
    assert response.json()["cpf"] is None


def test_inativar_cliente(client, dados_cliente):

    criado = client.post(
        "/clientes",
        json=dados_cliente
    ).json()

    response = client.patch(
        f"/clientes/{criado['id']}/inativar"
    )

    assert response.status_code == 200
    assert response.json()["ativo"] is False


def test_reativar_cliente(client, dados_cliente):

    criado = client.post(
        "/clientes",
        json=dados_cliente
    ).json()

    cliente_id = criado["id"]

    client.patch(
        f"/clientes/{cliente_id}/inativar"
    )

    response = client.patch(
        f"/clientes/{cliente_id}/ativar"
    )

    assert response.status_code == 200
    assert response.json()["ativo"] is True


def test_cliente_inexistente(client):

    response = client.get(
        "/clientes/2147483647"
    )

    assert response.status_code == 404


def test_paginacao(client):

    response = client.get(
        "/clientes?limite=1&offset=0"
    )

    assert response.status_code == 200
    assert len(response.json()) <= 1