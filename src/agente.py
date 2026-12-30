"""Etapa 4: o modelo escolhe a ferramenta, o Python calcula, o modelo explica.

O ciclo, sem framework de agentes:
1. a pergunta vai para o modelo junto com a lista de ferramentas;
2. o modelo responde pedindo uma ferramenta pelo nome;
3. o Python executa a função e devolve o resultado;
4. o modelo escreve a resposta usando esse resultado.
"""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

import openai
import pandas as pd
from dotenv import load_dotenv

from src import formato, metricas

ARQUIVO_ENV = Path(__file__).resolve().parent.parent / ".env"
MODELO_PADRAO = "openrouter/free"
MAXIMO_DE_RODADAS = 5
MENSAGENS_LEMBRADAS = 10

# O que alguns modelos mandam quando deveriam omitir o parâmetro.
VALORES_VAZIOS = (None, "", "None", "null")

INSTRUCOES = """Você é o Data Pilot, assistente de vendas de uma loja. Responda em português.
Regras:
- Todo número vem de uma ferramenta. Nunca invente, estime ou calcule um número por conta própria.
- Chame a ferramenta de novo a cada pergunta, mesmo que o assunto já tenha aparecido na conversa.
- Copie os valores exatamente como a ferramenta devolveu.
- Responda só ao que foi perguntado, em até três frases ou uma lista curta. Não acrescente notas, avisos nem ofertas.
- Em rankings, use uma linha por item e inclua o valor de cada um.
- Se nenhuma ferramenta responder à pergunta, diga isso e cite o que você consegue responder.
- Os dados são pedidos de 2025. Métricas de venda consideram só pedidos concluídos."""


class ErroDoModelo(Exception):
    """Falha ao falar com o modelo, com uma mensagem pronta para mostrar na tela."""


@dataclass
class Chamada:
    ferramenta: str
    argumentos: dict
    resultado: dict


@dataclass
class Resposta:
    texto: str
    chamadas: list[Chamada] = field(default_factory=list)


# --- Funções que o modelo pode chamar: cada uma embrulha uma métrica em texto formatado ---


def _receita_total(df):
    return {"receita_total": formato.reais(metricas.receita_total(df))}


def _total_pedidos(df):
    return {"pedidos_concluidos": metricas.total_pedidos(df)}


def _ticket_medio(df):
    return {"ticket_medio": formato.reais(metricas.ticket_medio(df))}


def _clientes_unicos(df):
    return {"clientes_unicos": metricas.clientes_unicos(df)}


def _taxa_cancelamento(df):
    return {"taxa_cancelamento": formato.percentual(metricas.taxa_cancelamento(df))}


def _receita_por_mes(df):
    tabela = metricas.receita_por_mes(df)
    if len(tabela) == 0:
        return {"meses": {}}
    melhor = tabela.loc[tabela["receita"].idxmax()]
    pior = tabela.loc[tabela["receita"].idxmin()]
    return {
        "meses": {formato.mes_curto(m): formato.reais(v) for m, v in zip(tabela["mes"], tabela["receita"])},
        "melhor_mes": f"{formato.mes_curto(melhor['mes'])}: {formato.reais(melhor['receita'])}",
        "pior_mes": f"{formato.mes_curto(pior['mes'])}: {formato.reais(pior['receita'])}",
    }


def _cidades_que_mais_vendem(df, quantidade=5):
    quantidade = int(quantidade)
    if quantidade < 1:
        raise ValueError("quantidade deve ser pelo menos 1")
    tabela = metricas.cidades_que_mais_vendem(df, quantidade)
    return {
        "cidades": [
            {"posicao": i, "cidade": c, "receita": formato.reais(r), "pedidos": int(p)}
            for i, (c, r, p) in enumerate(zip(tabela["cidade"], tabela["receita"], tabela["pedidos"]), 1)
        ]
    }


# nome: (função, descrição). A descrição é o que o modelo lê para decidir qual chamar.
FERRAMENTAS = {
    "receita_total": (
        _receita_total,
        "Receita total em reais (faturamento, quanto a loja vendeu) no ano todo. "
        "Para valores de um mês, use receita_por_mes.",
    ),
    "total_pedidos": (_total_pedidos, "Quantidade de pedidos concluídos (número de vendas)."),
    "ticket_medio": (_ticket_medio, "Ticket médio: valor médio em reais de cada pedido concluído."),
    "clientes_unicos": (_clientes_unicos, "Quantos clientes diferentes compraram."),
    "taxa_cancelamento": (_taxa_cancelamento, "Percentual de pedidos cancelados sobre todos os pedidos."),
    "receita_por_mes": (
        _receita_por_mes,
        "Receita de cada mês de 2025, com o melhor e o pior mês. "
        "Use para perguntas sobre um mês específico, evolução ou comparação entre meses.",
    ),
    "cidades_que_mais_vendem": (
        _cidades_que_mais_vendem,
        "Ranking das cidades por receita, da maior para a menor, com receita e pedidos de cada uma. "
        "Use para perguntas sobre cidades ou locais. São 12 cidades: para uma cidade específica, peça 12.",
    ),
}


def descrever_ferramentas(categorias: list[str]) -> list[dict]:
    """Monta a lista de ferramentas no formato que o modelo entende."""
    descricoes = []
    for nome, (_, descricao) in FERRAMENTAS.items():
        parametros = {
            "categoria": {
                "type": "string",
                "enum": categorias,
                "description": "Categoria de produto. Omita para considerar todas.",
            }
        }
        if nome == "cidades_que_mais_vendem":
            parametros["quantidade"] = {
                "type": "integer",
                "minimum": 1,
                "description": "Quantas cidades devolver. O padrão é 5.",
            }
        descricoes.append(
            {
                "type": "function",
                "function": {
                    "name": nome,
                    "description": descricao,
                    "parameters": {"type": "object", "properties": parametros, "required": []},
                },
            }
        )
    return descricoes


def executar(nome: str, argumentos_json: str | None, df: pd.DataFrame) -> Chamada:
    """Executa a ferramenta pedida. Um pedido inválido vira um erro que o modelo pode corrigir."""
    argumentos = {}
    try:
        argumentos = json.loads(argumentos_json or "{}") or {}
        if not isinstance(argumentos, dict):
            argumentos = {}
            raise ValueError("os argumentos devem ser um objeto JSON")
        if nome not in FERRAMENTAS:
            raise ValueError(f"ferramenta desconhecida. Disponíveis: {', '.join(FERRAMENTAS)}")

        parametros = {k: v for k, v in argumentos.items() if v not in VALORES_VAZIOS}
        categoria = parametros.pop("categoria", None)
        categorias = sorted(df["categoria"].unique())
        if categoria is not None and categoria not in categorias:
            raise ValueError(f"categoria desconhecida. Disponíveis: {', '.join(categorias)}")

        funcao, _ = FERRAMENTAS[nome]
        resultado = funcao(metricas.filtrar_categoria(df, categoria), **parametros)
        resultado = {"categoria": categoria or "todas", **resultado}
    except (ValueError, TypeError) as erro:
        resultado = {"erro": str(erro)}
    return Chamada(nome, argumentos, resultado)


# --- Conversa com o OpenRouter ---


def criar_cliente() -> openai.OpenAI:
    load_dotenv(ARQUIVO_ENV)
    chave = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not chave:
        raise ErroDoModelo(
            "Falta a chave do OpenRouter. Copie `.env.example` para `.env`, "
            "preencha `OPENROUTER_API_KEY` e reinicie o app."
        )
    return openai.OpenAI(
        base_url="https://openrouter.ai/api/v1", api_key=chave, timeout=60, max_retries=2
    )


def _perguntar_ao_modelo(cliente, mensagens, ferramentas):
    modelo = os.getenv("OPENROUTER_MODEL", "").strip() or MODELO_PADRAO
    try:
        retorno = cliente.chat.completions.create(model=modelo, messages=mensagens, tools=ferramentas)
    except openai.AuthenticationError as erro:
        raise ErroDoModelo("O OpenRouter recusou a chave. Confira o arquivo `.env`.") from erro
    except openai.RateLimitError as erro:
        if "per-day" in str(erro):
            raise ErroDoModelo("O limite diário do modelo gratuito acabou. Tente de novo amanhã.") from erro
        raise ErroDoModelo("Limite do modelo gratuito atingido. Aguarde um pouco e tente de novo.") from erro
    except openai.APIConnectionError as erro:  # inclui tempo esgotado
        raise ErroDoModelo("Sem resposta do OpenRouter. Confira a internet e tente de novo.") from erro
    except openai.APIStatusError as erro:
        raise ErroDoModelo(f"O OpenRouter devolveu o erro {erro.status_code}. Tente de novo.") from erro
    # O OpenRouter às vezes devolve sucesso sem nenhuma resposta dentro.
    if not retorno.choices:
        raise ErroDoModelo("O modelo não respondeu. Tente de novo.")
    return retorno.choices[0].message


def responder(pergunta: str, historico: list[dict], df: pd.DataFrame, cliente) -> Resposta:
    """Responde a uma pergunta. historico: mensagens anteriores, com role e content."""
    ferramentas = descrever_ferramentas(sorted(df["categoria"].unique()))
    mensagens = [
        {"role": "system", "content": INSTRUCOES},
        *historico[-MENSAGENS_LEMBRADAS:],
        {"role": "user", "content": pergunta},
    ]
    chamadas = []

    for _ in range(MAXIMO_DE_RODADAS):
        mensagem = _perguntar_ao_modelo(cliente, mensagens, ferramentas)

        if not mensagem.tool_calls:
            texto = (mensagem.content or "").strip()
            if not texto:
                raise ErroDoModelo("O modelo devolveu uma resposta vazia. Tente de novo.")
            return Resposta(texto, chamadas)

        mensagens.append(
            {
                "role": "assistant",
                "content": mensagem.content or "",
                "tool_calls": [
                    {
                        "id": pedido.id,
                        "type": "function",
                        "function": {
                            "name": pedido.function.name,
                            "arguments": pedido.function.arguments or "{}",
                        },
                    }
                    for pedido in mensagem.tool_calls
                ],
            }
        )
        for pedido in mensagem.tool_calls:
            chamada = executar(pedido.function.name, pedido.function.arguments, df)
            chamadas.append(chamada)
            mensagens.append(
                {
                    "role": "tool",
                    "tool_call_id": pedido.id,
                    "content": json.dumps(chamada.resultado, ensure_ascii=False),
                }
            )

    raise ErroDoModelo("O modelo não chegou a uma resposta. Tente reformular a pergunta.")
