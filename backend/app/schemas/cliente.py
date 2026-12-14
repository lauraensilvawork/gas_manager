from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)

from app.utils.validators import (
    validar_cpf,
    validar_telefone,
    validar_cep,
    validar_uf
)


class ClienteBase(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    nome: str = Field(min_length=2, max_length=150)
    telefone: str
    cpf: str | None = None
    cep: str | None = None

    logradouro: str = Field(
        min_length=1,
        max_length=200
    )

    numero: str = Field(
        min_length=1,
        max_length=20
    )

    bairro: str = Field(
        min_length=1,
        max_length=100
    )

    complemento: str | None = Field(
        default=None,
        max_length=150
    )

    cidade: str = Field(
        min_length=1,
        max_length=100
    )

    uf: str

    @field_validator("cpf")
    @classmethod
    def normalizar_cpf(cls, valor):
        return validar_cpf(valor)

    @field_validator("telefone")
    @classmethod
    def normalizar_telefone(cls, valor):
        return validar_telefone(valor)

    @field_validator("cep")
    @classmethod
    def normalizar_cep(cls, valor):
        return validar_cep(valor)

    @field_validator("uf")
    @classmethod
    def normalizar_uf(cls, valor):
        return validar_uf(valor)

    @field_validator("complemento")
    @classmethod
    def normalizar_complemento(cls, valor):
        return valor or None


class ClienteCreate(ClienteBase):
    pass


class ClienteUpdate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    nome: str | None = Field(
        default=None,
        min_length=2,
        max_length=150
    )

    telefone: str | None = None
    cpf: str | None = None
    cep: str | None = None

    logradouro: str | None = Field(
        default=None,
        min_length=1,
        max_length=200
    )

    numero: str | None = Field(
        default=None,
        min_length=1,
        max_length=20
    )

    bairro: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    complemento: str | None = Field(
        default=None,
        max_length=150
    )

    cidade: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    uf: str | None = None

    @field_validator(
        "nome",
        "telefone",
        "logradouro",
        "numero",
        "bairro",
        "cidade",
        "uf"
    )
    @classmethod
    def validar_campo_obrigatorio(cls, valor):
        if valor is None:
            raise ValueError(
                "Este campo não pode ser nulo."
            )
        return valor

    @field_validator("cpf")
    @classmethod
    def normalizar_cpf(cls, valor):
        return validar_cpf(valor)

    @field_validator("telefone")
    @classmethod
    def normalizar_telefone(cls, valor):
        if valor is not None:
            return validar_telefone(valor)
        return valor

    @field_validator("cep")
    @classmethod
    def normalizar_cep(cls, valor):
        return validar_cep(valor)

    @field_validator("uf")
    @classmethod
    def normalizar_uf(cls, valor):
        if valor is not None:
            return validar_uf(valor)
        return valor

    @field_validator("complemento")
    @classmethod
    def normalizar_complemento(cls, valor):
        return valor or None


class ClienteResponse(ClienteBase):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    ativo: bool
    criado_em: datetime
    atualizado_em: datetime