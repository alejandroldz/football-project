"""Chat libre con el analista IA de LaLiga."""

from __future__ import annotations

import streamlit as st

from common import ai_notice, anim_cls, chat_agent, footer, mark_seen, mobile_nav, page_header, stream_out, topbar
import streamlit.components.v1 as components

PAGE = "chat"
ANIM = anim_cls(PAGE)

topbar()
mobile_nav(PAGE)

with st.container(key="lali-chat-back"):
    st.page_link("app_pages/liga.py", label="Volver al panel", icon=":material/arrow_back:")

st.session_state.setdefault("messages", [])

page_header(
    "Analista IA",
    "Habla con el",
    "analista",
    "Pregunta por el estado de forma de un equipo, el pronóstico de un "
    "partido, una comparación histórica o la mejor apuesta de los próximos partidos. "
    "El agente consulta los datos y el modelo en tiempo real.",
    anim=ANIM,
)

ai_notice()
st.write("")

for message in st.session_state.messages:
    avatar = (
        ":material/psychology:"
        if message["role"] == "assistant"
        else ":material/sports_soccer:"
    )
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])

prompt: str | None = None

# Llegada desde "Preguntar sobre este partido": pregunta prellenada por URL.
pregunta_url = st.query_params.get("pregunta")
if pregunta_url:
    st.query_params.clear()
    prompt = pregunta_url

if not st.session_state.messages:
    suggestions = {
        ":blue[:material/help:] ¿Cómo llega el Real Madrid?": "¿Cómo llega el Real Madrid a su próximo partido?",
        ":green[:material/analytics:] Pronóstico del próximo partido del Barça": "¿Cuál es el pronóstico del próximo partido del Barcelona?",
        ":orange[:material/attach_money:] Mejor apuesta de los próximos partidos": "¿Cuál es la mejor apuesta para los próximos partidos?",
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
    with st.chat_message("user", avatar=":material/sports_soccer:"):
        st.write(prompt)

    with st.chat_message("assistant", avatar=":material/psychology:"):
        thinking = st.empty()
        thinking.html(
            '<div class="lali-typing"><i></i><i></i><i></i>'
            '<span class="lali-muted" style="font-size:0.8rem;margin-left:.4rem;">'
            "Consultando el histórico y el modelo…</span></div>"
        )
        response, failure = chat_agent(st.session_state.messages)
        thinking.empty()
        if response:
            texto = response.get("response", "") if isinstance(response, dict) else str(response)
            stream_out(texto)
            st.session_state.messages.append(
                {"role": "assistant", "content": texto}
            )
        else:
            st.error(
                "El analista no ha podido responder ahora mismo. Inténtalo de nuevo en unos segundos."
            )

    components.html(
        "<script>const d = window.parent.document;"
        "const m = d.querySelector('[data-testid=\"stMain\"]') || d.querySelector('section.main');"
        "if (m) { m.scrollTo({top: m.scrollHeight, behavior: 'smooth'}); }</script>",
        height=0,
    )

if st.session_state.messages:
    if st.button("Limpiar conversación", icon=":material/delete_sweep:", key="chat_clear"):
        st.session_state.messages = []
        st.rerun()


footer()

mark_seen(PAGE)
