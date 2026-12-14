
from decimal import Decimal

import pytest

from fastapi import HTTPException
from sqlalchemy import select

from app.models.movimentacao_estoque import (
    MovimentacaoEstoque
)

from app.services.cancelamento import (
    CancelamentoService
)

from app.schemas.cancelamento import (
    CancelamentoVendaCreate
)

from test_financeiro import (
    db,
    client,
    produto_id,
    cliente_id,
    vencimento,
    montar_venda,
    pagamento
)


def criar_venda_paga(client, produto_id):
    response = client.post(
        "/vendas",
        json=montar_venda(
            produto_id,
            pagamentos=[pagamento("110.00")]
        )
    )

    assert response.status_code == 201

    return response.json()


def dados_cancelamento():
    return {
        "motivo": "Cancelamento de teste",
        "devolucao_confirmada": True,
        "estorno_confirmado": True
    }


# ==========================================
# TESTE 1 - CANCELAR VENDA COM TROCA
# ==========================================

def test_cancelar_venda_com_troca(
    client,
    produto_id
):
    venda = criar_venda_paga(
        client,
        produto_id
    )

    venda_id = venda["venda"]["id"]

    response = client.post(
        f"/vendas/{venda_id}/cancelar",
        json=dados_cancelamento()
    )

    assert response.status_code == 200

    resultado = response.json()

    assert resultado["venda"]["status"] == "CANCELADA"

    assert (
        resultado["financeiro"]["status"]
        == "CANCELADO"
    )

    assert Decimal(
        resultado["financeiro"]["saldo_pendente"]
    ) == 0

    assert Decimal(
        resultado["financeiro"]["valor_recebido"]
    ) == 0

    saldo = client.get(
        f"/estoque/{produto_id}"
    ).json()

    assert saldo["quantidade_cheios"] == 100
    assert saldo["quantidade_vazios"] == 58
    assert saldo["quantidade_total"] == 158


# ==========================================
# TESTE 2 - CANCELAR VENDA SEM TROCA
# ==========================================

def test_cancelar_venda_sem_troca(
    client,
    produto_id
):
    dados = montar_venda(
        produto_id,
        pagamentos=[pagamento("260.00")]
    )

    dados["itens"][0]["tipo_venda"] = "SEM_TROCA"

    dados["itens"][0]["valor_vasilhame"] = "150.00"

    venda = client.post(
        "/vendas",
        json=dados
    )

    assert venda.status_code == 201

    venda_id = venda.json()["venda"]["id"]

    response = client.post(
        f"/vendas/{venda_id}/cancelar",
        json=dados_cancelamento()
    )

    assert response.status_code == 200

    saldo = client.get(
        f"/estoque/{produto_id}"
    ).json()

    assert saldo["quantidade_cheios"] == 100
    assert saldo["quantidade_vazios"] == 58
    assert saldo["quantidade_total"] == 158


# ==========================================
# TESTE 3 - CANCELAMENTO DUPLICADO
# ==========================================

def test_cancelamento_duplicado(
    client,
    produto_id
):
    venda = criar_venda_paga(
        client,
        produto_id
    )

    venda_id = venda["venda"]["id"]

    endpoint = f"/vendas/{venda_id}/cancelar"

    primeira = client.post(
        endpoint,
        json=dados_cancelamento()
    )

    assert primeira.status_code == 200

    segunda = client.post(
        endpoint,
        json=dados_cancelamento()
    )

    assert segunda.status_code == 409

    saldo = client.get(
        f"/estoque/{produto_id}"
    ).json()

    assert saldo["quantidade_cheios"] == 100


# ==========================================
# TESTE 4 - ESTORNO DOS PAGAMENTOS
# ==========================================

def test_cancelamento_estorna_pagamentos(
    client,
    produto_id
):
    venda = criar_venda_paga(
        client,
        produto_id
    )

    venda_id = venda["venda"]["id"]

    response = client.post(
        f"/vendas/{venda_id}/cancelar",
        json=dados_cancelamento()
    )

    assert response.status_code == 200

    pagamentos = (
        response.json()["financeiro"]["pagamentos"]
    )

    assert len(pagamentos) == 1

    assert pagamentos[0]["status"] == "ESTORNADO"

    assert pagamentos[0]["estornado_em"] is not None


# ==========================================
# TESTE 5 - CANCELAR VENDA FIADA
# ==========================================

def test_cancelar_venda_fiada(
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

    venda_id = venda.json()["venda"]["id"]

    response = client.post(
        f"/vendas/{venda_id}/cancelar",
        json={
            "motivo": "Cliente desistiu",
            "devolucao_confirmada": True
        }
    )

    assert response.status_code == 200

    financeiro = response.json()["financeiro"]

    assert financeiro["status"] == "CANCELADO"

    assert Decimal(
        financeiro["saldo_pendente"]
    ) == 0


# ==========================================
# TESTE 6 - ESTORNO INDIVIDUAL
# ==========================================

def test_estorno_individual(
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
            pagamentos=[pagamento("110.00")]
        )
    )

    assert venda.status_code == 201

    resultado = venda.json()

    venda_id = resultado["venda"]["id"]

    pagamento_id = (
        resultado["financeiro"]["pagamentos"][0]["id"]
    )

    response = client.post(
        f"/financeiro/pagamentos/{pagamento_id}/estornar",
        json={
            "motivo": "Recebimento incorreto",
            "estorno_confirmado": True,
            "data_vencimento": vencimento
        }
    )

    assert response.status_code == 200

    financeiro = response.json()

    assert financeiro["status"] == "PENDENTE"

    assert Decimal(
        financeiro["saldo_pendente"]
    ) == Decimal("110.00")

    consulta = client.get(
        f"/vendas/{venda_id}"
    ).json()

    assert consulta["venda"]["status"] == "REALIZADA"

    saldo = client.get(
        f"/estoque/{produto_id}"
    ).json()

    assert saldo["quantidade_cheios"] == 99
    assert saldo["quantidade_vazios"] == 59


# ==========================================
# TESTE 7 - ESTORNO DUPLICADO
# ==========================================

def test_estorno_duplicado(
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
            pagamentos=[pagamento("110.00")]
        )
    )

    assert venda.status_code == 201

    pagamento_id = (
        venda.json()["financeiro"]["pagamentos"][0]["id"]
    )

    endpoint = (
        f"/financeiro/pagamentos/{pagamento_id}/estornar"
    )

    dados = {
        "motivo": "Estorno de teste",
        "estorno_confirmado": True,
        "data_vencimento": vencimento
    }

    primeira = client.post(
        endpoint,
        json=dados
    )

    assert primeira.status_code == 200

    segunda = client.post(
        endpoint,
        json=dados
    )

    assert segunda.status_code == 409


# ==========================================
# TESTE 8 - CANCELAMENTO SEM DEVOLUCAO
# ==========================================

def test_cancelamento_sem_devolucao(
    client,
    produto_id
):
    venda = criar_venda_paga(
        client,
        produto_id
    )

    venda_id = venda["venda"]["id"]

    response = client.post(
        f"/vendas/{venda_id}/cancelar",
        json={
            "motivo": "Teste sem devolução",
            "devolucao_confirmada": False,
            "estorno_confirmado": True
        }
    )

    assert response.status_code == 422


# ==========================================
# TESTE 9 - CANCELAMENTO SEM ESTORNO
# ==========================================

def test_cancelamento_sem_estorno(
    client,
    produto_id
):
    venda = criar_venda_paga(
        client,
        produto_id
    )

    venda_id = venda["venda"]["id"]

    response = client.post(
        f"/vendas/{venda_id}/cancelar",
        json={
            "motivo": "Teste sem estorno",
            "devolucao_confirmada": True,
            "estorno_confirmado": False
        }
    )

    assert response.status_code == 422


# ==========================================
# TESTE 10 - ROLLBACK DO CANCELAMENTO
# ==========================================

def test_rollback_cancelamento(
    client,
    db,
    produto_id,
    monkeypatch
):
    venda = criar_venda_paga(
        client,
        produto_id
    )

    venda_id = venda["venda"]["id"]

    service = CancelamentoService(db)

    original = service.reverter_estoque

    def falha_simulada(venda):
        original(venda)

        raise RuntimeError(
            "Falha simulada no cancelamento."
        )

    monkeypatch.setattr(
        service,
        "reverter_estoque",
        falha_simulada
    )

    with pytest.raises(RuntimeError):

        service.cancelar_venda(
            venda_id,
            CancelamentoVendaCreate(
                **dados_cancelamento()
            )
        )

    resultado = client.get(
        f"/vendas/{venda_id}"
    ).json()

    assert resultado["venda"]["status"] == "REALIZADA"

    assert resultado["financeiro"]["status"] == "PAGO"

    saldo = client.get(
        f"/estoque/{produto_id}"
    ).json()

    assert saldo["quantidade_cheios"] == 99
    assert saldo["quantidade_vazios"] == 59


# ==========================================
# TESTE 11 - HISTORICO DO CANCELAMENTO
# ==========================================

def test_historico_cancelamento(
    client,
    db,
    produto_id
):
    venda = criar_venda_paga(
        client,
        produto_id
    )

    venda_id = venda["venda"]["id"]

    item_id = venda["venda"]["itens"][0]["id"]

    response = client.post(
        f"/vendas/{venda_id}/cancelar",
        json=dados_cancelamento()
    )

    assert response.status_code == 200

    consulta = (
        select(MovimentacaoEstoque)
        .where(
            MovimentacaoEstoque.item_venda_id
            == item_id
        )
        .order_by(MovimentacaoEstoque.id)
    )

    movimentos = db.scalars(consulta).all()

    assert len(movimentos) == 2

    assert movimentos[0].tipo == "VENDA_COM_TROCA"

    assert (
        movimentos[1].tipo
        == "CANCELAMENTO_COM_TROCA"
    )

    assert sum(
        m.variacao_cheios
        for m in movimentos
    ) == 0

    assert sum(
        m.variacao_vazios
        for m in movimentos
    ) == 0


# ==========================================
# TESTE 12 - SALDO INSUFICIENTE PARA REVERSAO
# ==========================================

def test_cancelamento_sem_vasilhames_vazios(
    client,
    produto_id
):
    venda = criar_venda_paga(
        client,
        produto_id
    )

    venda_id = venda["venda"]["id"]

    ajuste = client.post(
        "/estoque/ajustar",
        json={
            "produto_id": produto_id,
            "quantidade_cheios": 99,
            "quantidade_vazios": 0,
            "observacao": "Contagem física de teste"
        }
    )

    assert ajuste.status_code == 201

    response = client.post(
        f"/vendas/{venda_id}/cancelar",
        json=dados_cancelamento()
    )

    assert response.status_code == 409

    consulta = client.get(
        f"/vendas/{venda_id}"
    ).json()

    assert consulta["venda"]["status"] == "REALIZADA"

    assert consulta["financeiro"]["status"] == "PAGO"
