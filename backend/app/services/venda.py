from collections import defaultdict
from datetime import datetime
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.enums.venda import TipoVenda, StatusVenda

from app.repositories.venda import VendaRepository

from app.schemas.venda import VendaCreate

from app.services.estoque import EstoqueService


class VendaService:

    def __init__(self, db: Session):

        self.db = db

        self.repository = VendaRepository(db)
        self.estoque_service = EstoqueService(db)

    def validar_cliente(self, cliente_id: int | None):

        if cliente_id is None:
            return

        cliente = self.repository.buscar_cliente(
            cliente_id
        )

        if cliente is None:

            raise HTTPException(
                status_code=404,
                detail="Cliente não encontrado."
            )

        if not cliente.ativo:

            raise HTTPException(
                status_code=409,
                detail="O cliente está inativo."
            )

    def validar_estoque(self, itens):

        quantidades = defaultdict(int)

        for item in itens:

            quantidades[item.produto_id] += (
                item.quantidade
            )

        for produto_id in sorted(quantidades):

            produto = (
                self.estoque_service.validar_produto(
                    produto_id
                )
            )

            estoque = (
                self.estoque_service
                .obter_estoque_bloqueado(produto_id)
            )

            if (
                estoque.quantidade_cheios
                < quantidades[produto_id]
            ):

                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"Estoque insuficiente para "
                        f"{produto.nome}. "
                        f"Disponível: "
                        f"{estoque.quantidade_cheios}. "
                        f"Solicitado: "
                        f"{quantidades[produto_id]}."
                    )
                )

    def calcular_total(self, itens):

        limite = Decimal("999999999999.99")

        total = sum(
            (item.valor_total for item in itens),
            Decimal("0.00")
        )

        if total <= 0 or total > limite:

            raise HTTPException(
                status_code=422,
                detail="Valor total da venda inválido."
            )

        return total

    def registrar(self, dados: VendaCreate):

        # O chamador controla o commit e o rollback.

        self.validar_cliente(dados.cliente_id)

        valor_total = self.calcular_total(
            dados.itens
        )

        self.validar_estoque(dados.itens)

        venda = self.repository.criar_venda({
            "cliente_id": dados.cliente_id,
            "valor_total": valor_total,
            "status": StatusVenda.REALIZADA.value,
            "observacao": dados.observacao
        })

        for dados_item in dados.itens:

            item = self.repository.criar_item({
                "venda_id": venda.id,
                "produto_id": dados_item.produto_id,
                "tipo_venda": dados_item.tipo_venda.value,
                "quantidade": dados_item.quantidade,
                "valor_unitario": dados_item.valor_unitario,
                "valor_vasilhame": dados_item.valor_vasilhame,
                "valor_total": dados_item.valor_total
            })

            self.estoque_service.registrar_saida_venda(
                produto_id=item.produto_id,
                item_venda_id=item.id,
                quantidade=item.quantidade,
                com_troca=(
                    dados_item.tipo_venda
                    == TipoVenda.COM_TROCA
                )
            )

        return self.buscar(venda.id)

    def buscar(self, venda_id: int):

        venda = self.repository.buscar_por_id(
            venda_id
        )

        if venda is None:

            raise HTTPException(
                status_code=404,
                detail="Venda não encontrada."
            )

        return venda

    def listar(
        self,
        cliente_id: int | None = None,
        status: StatusVenda | None = None,
        data_inicio: datetime | None = None,
        data_fim: datetime | None = None,
        limite: int = 50,
        offset: int = 0
    ):

        return self.repository.listar(
            cliente_id=cliente_id,
            status=status.value if status else None,
            data_inicio=data_inicio,
            data_fim=data_fim,
            limite=limite,
            offset=offset
        )