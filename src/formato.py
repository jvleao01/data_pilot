"""Formatação brasileira de números, usada nas telas."""

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def numero(valor: float, casas: int = 0) -> str:
    """1234.5 com 2 casas vira 1.234,50."""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def reais(valor: float) -> str:
    return f"R$ {numero(valor, 2)}"


def percentual(valor: float) -> str:
    return f"{numero(valor, 1)}%"


def mes_curto(mes: str) -> str:
    """2025-03 vira mar/25."""
    ano, numero_mes = mes.split("-")
    return f"{MESES[int(numero_mes) - 1]}/{ano[2:]}"
