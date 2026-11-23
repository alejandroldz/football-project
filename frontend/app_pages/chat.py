"""Chat libre con el analista IA de LaLiga."""

from __future__ import annotations

import streamlit as st

from common import chat_agent, hero

st.session_state.setdefault("messages", [])

hero(
    "Analista IA",
    "Habla con el",
    "analista",
    (
        "Pregunta por el estado de forma de un equipo, el pronóstico de un "
        "partido, una comparación histórica o la mejor apuesta de la jornada. "
        "El agente consulta el dataset y el modelo en tiempo real a través de "
        "la API."
    ),
    chips=[
        ("Motor", "LLM + tools"),
        ("Datos", "Histórico completo"),
        ("Modelo", "XGBoost 1X2"),
    ],
)

st.write("")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt: str | None = None

if not st.session_state.messages:
    suggestions = {
        ":blue[:material/help:] ¿Cómo llega el Real Madrid?": "¿Cómo llega el Real Madrid a su próximo partido?",
        ":green[:material/analytics:] Pronóstico Barcelona vs Villarreal": "¿Cuál es el pronóstico del partido Barcelona vs Villarreal?",
        ":orange[:material/attach_money:] Mejor apuesta de la jornada": "¿Cuál es la mejor apuesta para esta jornada?",
        ":violet[:material/history:] Historial Barcelona vs Real Madrid": "Resume el historial reciente entre Barcelona y Real Madrid.",
    }
    picked = st.pills(
        "Prueba a preguntar:",
        list(suggestions.keys()),
        label_visibility="collapsed",
        key="chat_suggestions",
    )
    if picked:
        prompt = suggestions[picked]

typed = st.chat_input("Pregúntale al analista…", key="chat_input")
if typed:
    prompt = typed

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Consultando el histórico y el modelo…"):
            response, failure = chat_agent(st.session_state.messages)
        if response:
            texto = response.get("response", "") if isinstance(response, dict) else str(response)
            st.markdown(texto)
            st.session_state.messages.append(
                {"role": "assistant", "content": texto}
            )
        else:
            st.error(
                "El agente no respondió. Comprueba que la API esté en ejecución "
                f"y que exista un proveedor LLM configurado.\n\n`{failure or 'sin detalle'}`"
            )

if st.session_state.messages:
    if st.button("Limpiar conversación", icon=":material/delete_sweep:", key="chat_clear"):
        st.session_state.messages = []
        st.rerun()
