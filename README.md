# Data Pilot

Painel de vendas em Python que também conversa: você pergunta em português e um agente de IA
responde com as métricas que o código calculou.

**O Python calcula, a IA só explica.** O modelo escolhe qual função chamar, e cada resposta
mostra a função usada e o resultado que ela devolveu.

![Painel de vendas](docs/img/painel.png)

![Conversa com os dados](docs/img/conversa.png)

## O que ele faz

- **Painel:** receita total, pedidos, ticket médio, clientes únicos, taxa de cancelamento,
  receita por mês e cidades que mais vendem, com filtro por categoria.
- **Conversa:** perguntas como "Qual o melhor mês em Móveis?" ou "Quais as 3 cidades que mais vendem?".

O tema é escuro e o layout se adapta a computador, tablet e celular.

Painel e conversa usam as mesmas funções, por isso os números batem.

## Como instalar e rodar

Testado com Python 3.14, no Windows. Na pasta do projeto:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.limpeza
streamlit run app.py
```

No Linux ou macOS, ative o ambiente com `source .venv/bin/activate`.

### Configurar o chat

O painel funciona sem chave. Para a conversa:

1. Crie uma conta e uma chave no [OpenRouter](https://openrouter.ai/keys).
2. Copie `.env.example` para `.env`.
3. Preencha `OPENROUTER_API_KEY` e reinicie o app.

O modelo padrão é o gratuito `openrouter/free`. Ele tem limite diário e sorteia um modelo a cada
chamada, então a velocidade e a redação variam, e uma resposta pode falhar. Se trocar
`OPENROUTER_MODEL`, confira se o modelo suporta chamada de ferramentas.

## Ferramentas do agente

| Ferramenta | O que responde |
|---|---|
| `receita_total` | Quanto a loja vendeu |
| `total_pedidos` | Quantos pedidos foram concluídos |
| `ticket_medio` | Valor médio de cada pedido |
| `clientes_unicos` | Quantos clientes diferentes compraram |
| `taxa_cancelamento` | Percentual de pedidos cancelados |
| `receita_por_mes` | Receita de cada mês, com o melhor e o pior |
| `cidades_que_mais_vendem` | Ranking de cidades por receita |

Todas aceitam `categoria`. A de cidades também aceita `quantidade`.

## Melhoria escolhida: cidades que mais vendem

Uma única função, `cidades_que_mais_vendem`, alimenta um gráfico novo no painel e uma ferramenta
nova, com parâmetro, no chat.

## Os dados

`data/sales.csv` tem 500 pedidos de 2025 e veio do repositório
[namaca/data-pilot](https://github.com/namaca/data-pilot). Só o CSV foi aproveitado.

A limpeza converte as datas, unifica cinco grafias de status em duas, descarta linhas inválidas ou
repetidas e cria a coluna de receita. Neste arquivo não havia linhas inválidas nem repetidas.
O resultado, `data/sales_limpo.csv`, usa `;` como separador e vírgula como decimal.

Só pedidos concluídos (295) contam como venda. A taxa de cancelamento usa todos os 500.

## Estrutura

```
app.py              menu e configuração da página
paginas/painel.py   filtro, cards e gráficos
paginas/conversa.py chat com os dados
src/dados.py        carregamento dos dados com cache
src/limpeza.py      do CSV original ao arquivo limpo
src/metricas.py     todos os cálculos
src/graficos.py     gráficos em Plotly
src/formato.py      números no padrão brasileiro
src/agente.py       ferramentas e conversa com o OpenRouter
.streamlit/         tema escuro e configuração do app
docs/img/           prints usados neste README
```
