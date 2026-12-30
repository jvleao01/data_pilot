"""Página da conversa: o usuário pergunta e o agente responde."""

import streamlit as st

from src import agente
from src.dados import carregar_dados

SUGESTOES = {
    "Qual foi a receita total?": ":material/payments:",
    "Qual foi o melhor mês em Móveis?": ":material/calendar_month:",
    "Quais as 3 cidades que mais vendem?": ":material/location_on:",
    "Qual a taxa de cancelamento?": ":material/cancel:",
}
AVATARES = {"user": ":material/person:", "assistant": ":material/smart_toy:"}

# Texto corrido é mais fácil de ler numa coluna estreita.
st.set_page_config(layout="centered")


def mostrar_mensagem(mensagem: dict) -> None:
    papel = mensagem["role"]
    with st.chat_message(papel, avatar=AVATARES[papel]):
        # Sem a barra, o Streamlit lê o trecho entre dois "$" como fórmula matemática.
        st.markdown(mensagem["content"].replace("\\$", "$").replace("$", "\\$"))
        if papel == "user":
            return
        # Tentativas com erro, que o modelo corrigiu depois, não calcularam nada.
        chamadas = [c for c in mensagem["chamadas"] if "erro" not in c.resultado]
        if not chamadas:
            st.caption(":material/warning: Nenhum cálculo foi consultado nesta resposta.")
            return
        nomes = ", ".join(dict.fromkeys(c.ferramenta for c in chamadas))
        with st.expander(f"Calculado por: {nomes}", icon=":material/calculate:"):
            for chamada in chamadas:
                st.json({"argumentos": chamada.argumentos, "resultado": chamada.resultado})


df = carregar_dados()
mensagens = st.session_state.setdefault("mensagens", [])

st.title("Conversa com os dados", icon=":material/forum:")
st.caption("O Python calcula, a IA só explica. Cada resposta mostra a função usada.")
if mensagens:
    st.button("Nova conversa", icon=":material/refresh:", on_click=mensagens.clear)

for mensagem in mensagens:
    mostrar_mensagem(mensagem)

pergunta = st.chat_input("Pergunte sobre as vendas", submit_mode="disable")

if not mensagens:
    espaco = st.empty()
    with espaco.container():
        with st.grid(2, min_column_width=260):
            for texto, icone in SUGESTOES.items():
                if st.button(texto, icon=icone, width="stretch", wrap=True):
                    pergunta = texto
    if pergunta:
        espaco.empty()

if pergunta:
    nova = {"role": "user", "content": pergunta}
    mostrar_mensagem(nova)
    historico = [{"role": m["role"], "content": m["content"]} for m in mensagens]
    try:
        with st.spinner("Consultando os dados..."):
            resposta = agente.responder(pergunta, historico, df, agente.criar_cliente())
    except agente.ErroDoModelo as erro:
        # A pergunta que falhou não entra no histórico, para não confundir a próxima.
        st.error(str(erro), icon=":material/error:")
    else:
        mensagens.extend(
            [nova, {"role": "assistant", "content": resposta.texto, "chamadas": resposta.chamadas}]
        )
        st.rerun()
