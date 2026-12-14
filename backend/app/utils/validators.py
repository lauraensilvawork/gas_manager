import re


UFS_VALIDAS = {
    "AC", "AL", "AP", "AM", "BA", "CE",
    "DF", "ES", "GO", "MA", "MT", "MS",
    "MG", "PA", "PB", "PR", "PE", "PI",
    "RJ", "RN", "RS", "RO", "RR", "SC",
    "SP", "SE", "TO"
}


def somente_numeros(valor: str) -> str:
    return re.sub(r"[^0-9]", "", valor)


def validar_cpf(valor: str | None) -> str | None:

    if valor is None or not valor.strip():
        return None

    if not re.fullmatch(r"[0-9.\-\s]+", valor):
        raise ValueError("CPF inválido.")

    cpf = somente_numeros(valor)

    if len(cpf) != 11:
        raise ValueError("O CPF deve possuir 11 dígitos.")

    if len(set(cpf)) == 1:
        raise ValueError("CPF inválido.")

    for posicao in (9, 10):

        soma = sum(
            int(cpf[i]) * (posicao + 1 - i)
            for i in range(posicao)
        )

        digito = (soma * 10) % 11

        if digito == 10:
            digito = 0

        if digito != int(cpf[posicao]):
            raise ValueError("CPF inválido.")

    return cpf


def validar_telefone(valor: str) -> str:

    if not re.fullmatch(r"[0-9()\-\s]+", valor):
        raise ValueError("Telefone inválido.")

    telefone = somente_numeros(valor)

    if len(telefone) not in (10, 11):
        raise ValueError(
            "Informe um telefone com DDD e 10 ou 11 dígitos."
        )

    return telefone


def validar_cep(valor: str | None) -> str | None:

    if valor is None or not valor.strip():
        return None

    if not re.fullmatch(r"[0-9\-\s]+", valor):
        raise ValueError("CEP inválido.")

    cep = somente_numeros(valor)

    if len(cep) != 8:
        raise ValueError("O CEP deve possuir 8 dígitos.")

    return cep


def validar_uf(valor: str) -> str:

    uf = valor.strip().upper()

    if uf not in UFS_VALIDAS:
        raise ValueError("UF inválida.")

    return uf