
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.enums.estoque import TipoMovimentacao
from app.repositories.estoque import EstoqueRepository

from app.schemas.estoque import (
    EstoqueInicial,
    ReabastecimentoCreate,
    AquisicaoVasilhame,
    RetiradaVasilhame,
    AjusteInventario
)


class EstoqueService:

    def __init__(self, db: Session):
        self.db = db
        self.repository = EstoqueRepository(db)

    # ==========================================
    # CONSULTAS
    # ==========================================

    def formatar_estoque(self, produto, estoque):
        cheios = (
            estoque.quantidade_cheios
            if estoque else 0
        )

        vazios = (
            estoque.quantidade_vazios
            if estoque else 0
        )

        return {
            "produto_id": produto.id,
            "codigo": produto.codigo,
            "nome": produto.nome,
            "categoria": produto.categoria,
            "ativo": produto.ativo,
            "quantidade_cheios": cheios,
            "quantidade_vazios": vazios,
            "quantidade_total": cheios + vazios,
            "inicializado": (
                estoque.inicializado
                if estoque else False
            ),
            "atualizado_em": (
                estoque.atualizado_em
                if estoque else None
            )
        }

    def listar(self):
        registros = self.repository.listar()

        return [
            self.formatar_estoque(produto, estoque)
            for produto, estoque in registros
        ]

    def buscar(self, produto_id: int):
        registros = self.repository.listar(
            produto_id=produto_id
        )

        if not registros:
            raise HTTPException(
                status_code=404,
                detail="Produto não encontrado."
            )

        produto, estoque = registros[0]

        return self.formatar_estoque(
            produto,
            estoque
        )

    # ==========================================
    # VALIDACOES
    # ==========================================

    def validar_produto(
        self,
        produto_id: int,
        exigir_ativo: bool = True
    ):
        produto = self.repository.buscar_produto(
            produto_id,
            bloquear=True
        )

        if produto is None:
            raise HTTPException(
                status_code=404,
                detail="Produto não encontrado."
            )

        if exigir_ativo and not produto.ativo:
            raise HTTPException(
                status_code=409,
                detail="O produto está inativo."
            )

        return produto

    def obter_estoque_bloqueado(
        self,
        produto_id: int
    ):
        estoque = self.repository.buscar_estoque(
            produto_id,
            bloquear=True
        )

        if estoque is None or not estoque.inicializado:
            raise HTTPException(
                status_code=409,
                detail="O estoque ainda não foi inicializado."
            )

        return estoque

    # ==========================================
    # MOVIMENTACAO CENTRALIZADA
    # ==========================================

    def aplicar_movimentacao(
        self,
        estoque,
        tipo: TipoMovimentacao,
        variacao_cheios: int,
        variacao_vazios: int,
        custo_unitario: Decimal | None = None,
        quantidade_custo: int | None = None,
        observacao: str | None = None,
        item_venda_id: int | None = None
    ):
        cheios_anterior = estoque.quantidade_cheios
        vazios_anterior = estoque.quantidade_vazios

        cheios_posterior = (
            cheios_anterior + variacao_cheios
        )

        vazios_posterior = (
            vazios_anterior + variacao_vazios
        )

        if cheios_posterior < 0:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Quantidade insuficiente de "
                    "vasilhames cheios."
                )
            )

        if vazios_posterior < 0:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Quantidade insuficiente de "
                    "vasilhames vazios."
                )
            )

        custo_total = None

        if custo_unitario is not None:
            if quantidade_custo is None or quantidade_custo <= 0:
                raise ValueError(
                    "Quantidade de custo inválida."
                )

            custo_total = (
                custo_unitario * quantidade_custo
            )

            if custo_total > Decimal("999999999999.99"):
                raise HTTPException(
                    status_code=422,
                    detail="Custo total excede o limite permitido."
                )

        estoque.quantidade_cheios = cheios_posterior
        estoque.quantidade_vazios = vazios_posterior

        movimentacao = self.repository.registrar_movimentacao({
            "produto_id": estoque.produto_id,
            "item_venda_id": item_venda_id,
            "tipo": tipo.value,
            "variacao_cheios": variacao_cheios,
            "variacao_vazios": variacao_vazios,
            "saldo_cheios_anterior": cheios_anterior,
            "saldo_vazios_anterior": vazios_anterior,
            "saldo_cheios_posterior": cheios_posterior,
            "saldo_vazios_posterior": vazios_posterior,
            "custo_unitario": custo_unitario,
            "custo_total": custo_total,
            "observacao": observacao
        })

        return movimentacao

    # ==========================================
    # SALDO INICIAL
    # ==========================================

    def inicializar(self, dados: EstoqueInicial):
        try:
            self.validar_produto(dados.produto_id)

            estoque = self.repository.buscar_estoque(
                dados.produto_id,
                bloquear=True
            )

            if estoque is not None and estoque.inicializado:
                raise HTTPException(
                    status_code=409,
                    detail="O estoque já foi inicializado."
                )

            if estoque is None:
                estoque = self.repository.criar_estoque(
                    dados.produto_id
                )

            movimentacao = self.aplicar_movimentacao(
                estoque=estoque,
                tipo=TipoMovimentacao.SALDO_INICIAL,
                variacao_cheios=dados.quantidade_cheios,
                variacao_vazios=dados.quantidade_vazios,
                observacao=(
                    dados.observacao
                    or "Cadastro do saldo inicial."
                )
            )

            estoque.inicializado = True

            self.db.commit()
            self.db.refresh(movimentacao)

            return movimentacao

        except Exception:
            self.db.rollback()
            raise

    # ==========================================
    # REABASTECIMENTO
    # ==========================================

    def reabastecer(
        self,
        dados: ReabastecimentoCreate
    ):
        try:
            self.validar_produto(dados.produto_id)

            estoque = self.obter_estoque_bloqueado(
                dados.produto_id
            )

            movimentacao = self.aplicar_movimentacao(
                estoque=estoque,
                tipo=TipoMovimentacao.REABASTECIMENTO,
                variacao_cheios=dados.quantidade,
                variacao_vazios=-dados.quantidade,
                custo_unitario=dados.custo_unitario,
                quantidade_custo=dados.quantidade,
                observacao=dados.observacao
            )

            self.db.commit()
            self.db.refresh(movimentacao)

            return movimentacao

        except Exception:
            self.db.rollback()
            raise

    # ==========================================
    # AQUISICAO DE VASILHAMES
    # ==========================================

    def adquirir(self, dados: AquisicaoVasilhame):
        try:
            self.validar_produto(dados.produto_id)

            estoque = self.obter_estoque_bloqueado(
                dados.produto_id
            )

            if dados.estado == "CHEIO":
                tipo = TipoMovimentacao.AQUISICAO_CHEIO
                variacao_cheios = dados.quantidade
                variacao_vazios = 0

            else:
                tipo = TipoMovimentacao.AQUISICAO_VAZIO
                variacao_cheios = 0
                variacao_vazios = dados.quantidade

            movimentacao = self.aplicar_movimentacao(
                estoque=estoque,
                tipo=tipo,
                variacao_cheios=variacao_cheios,
                variacao_vazios=variacao_vazios,
                custo_unitario=dados.custo_unitario,
                quantidade_custo=dados.quantidade,
                observacao=dados.observacao
            )

            self.db.commit()
            self.db.refresh(movimentacao)

            return movimentacao

        except Exception:
            self.db.rollback()
            raise

    # ==========================================
    # RETIRADA DE VASILHAMES
    # ==========================================

    def retirar(self, dados: RetiradaVasilhame):
        try:
            self.validar_produto(
                dados.produto_id,
                exigir_ativo=False
            )

            estoque = self.obter_estoque_bloqueado(
                dados.produto_id
            )

            if dados.estado == "CHEIO":
                tipo = TipoMovimentacao.RETIRADA_CHEIO
                variacao_cheios = -dados.quantidade
                variacao_vazios = 0

            else:
                tipo = TipoMovimentacao.RETIRADA_VAZIO
                variacao_cheios = 0
                variacao_vazios = -dados.quantidade

            movimentacao = self.aplicar_movimentacao(
                estoque=estoque,
                tipo=tipo,
                variacao_cheios=variacao_cheios,
                variacao_vazios=variacao_vazios,
                observacao=dados.observacao
            )

            self.db.commit()
            self.db.refresh(movimentacao)

            return movimentacao

        except Exception:
            self.db.rollback()
            raise

    # ==========================================
    # AJUSTE DE INVENTARIO
    # ==========================================

    def ajustar(self, dados: AjusteInventario):
        try:
            self.validar_produto(
                dados.produto_id,
                exigir_ativo=False
            )

            estoque = self.obter_estoque_bloqueado(
                dados.produto_id
            )

            variacao_cheios = (
                dados.quantidade_cheios
                - estoque.quantidade_cheios
            )

            variacao_vazios = (
                dados.quantidade_vazios
                - estoque.quantidade_vazios
            )

            if variacao_cheios == 0 and variacao_vazios == 0:
                raise HTTPException(
                    status_code=409,
                    detail="Não existem diferenças para ajustar."
                )

            movimentacao = self.aplicar_movimentacao(
                estoque=estoque,
                tipo=TipoMovimentacao.AJUSTE_INVENTARIO,
                variacao_cheios=variacao_cheios,
                variacao_vazios=variacao_vazios,
                observacao=dados.observacao
            )

            self.db.commit()
            self.db.refresh(movimentacao)

            return movimentacao

        except Exception:
            self.db.rollback()
            raise

    # ==========================================
    # SAIDA DE ESTOQUE POR VENDA
    # ==========================================

    def registrar_saida_venda(
        self,
        produto_id: int,
        item_venda_id: int,
        quantidade: int,
        com_troca: bool
    ):
        if quantidade <= 0:
            raise ValueError("Quantidade inválida.")

        self.validar_produto(produto_id)

        estoque = self.obter_estoque_bloqueado(
            produto_id
        )

        if com_troca:
            tipo = TipoMovimentacao.VENDA_COM_TROCA
            variacao_vazios = quantidade

        else:
            tipo = TipoMovimentacao.VENDA_SEM_TROCA
            variacao_vazios = 0

        return self.aplicar_movimentacao(
            estoque=estoque,
            tipo=tipo,
            variacao_cheios=-quantidade,
            variacao_vazios=variacao_vazios,
            item_venda_id=item_venda_id,
            observacao="Saída referente à venda."
        )

    # ==========================================
    # HISTORICO
    # ==========================================

    def listar_movimentacoes(
        self,
        produto_id: int | None = None,
        tipo: TipoMovimentacao | None = None,
        limite: int = 50,
        offset: int = 0
    ):
        return self.repository.listar_movimentacoes(
            produto_id=produto_id,
            tipo=tipo.value if tipo else None,
            limite=limite,
            offset=offset
        )
