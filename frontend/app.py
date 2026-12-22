import os
import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(
    page_title="TN Schemes AI",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Light & colorful modern GenAI UI CSS
st.markdown(
    """
    <style>
        /* Hide default Streamlit chrome */
        #MainMenu, footer {visibility: hidden;}
        header[data-testid="stHeader"] {background: transparent;}

        /* Main bright canvas & soft tinted sidebar */
        .stApp {
            background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
            color: #0f172a;
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #eff6ff 0%, #f5f3ff 100%);
            border-right: 1px solid #e2e8f0;
        }

        /* Force dark readable text everywhere in sidebar */
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
            color: #1e293b !important;
        }
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
            color: #475569 !important;
            font-weight: 600;
            letter-spacing: 0.04em;
        }

        /* Centered ChatGPT-like reading column */
        .main .block-container {
            max-width: 820px;
            padding-top: 2rem;
            padding-bottom: 6rem;
        }

        /* Fix bottom chat input bar background (removes the black strip) */
        div[data-testid="stBottom"],
        div[data-testid="stBottom"] > div,
        div[data-testid="stChatInput"] {
            background: #ffffff !important;
        }
        div[data-testid="stChatInput"] > div {
            background-color: #ffffff !important;
            border: 2px solid #c7d2fe !important;
            border-radius: 24px !important;
        }
        div[data-testid="stChatInput"] textarea {
            background-color: #ffffff !important;
            color: #0f172a !important;
        }
        div[data-testid="stChatInput"] textarea::placeholder {
            color: #64748b !important;
        }
        div[data-testid="stChatInput"] button {
            background-color: #4f46e5 !important;
            color: #ffffff !important;
            border-radius: 50% !important;
        }

        /* User message: vibrant right-aligned pill bubble */
        div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) {
            flex-direction: row-reverse;
            background-color: transparent;
            padding: 0.4rem 0;
        }
        div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) > div[data-testid="stChatMessageContent"] {
            background: linear-gradient(135deg, #2563eb 0%, #7c3aed 100%);
            color: #ffffff;
            border-radius: 18px 18px 4px 18px;
            padding: 0.7rem 1.15rem;
            max-width: 78%;
            margin-left: auto;
            width: fit-content;
            box-shadow: 0 4px 12px rgba(79, 70, 229, 0.18);
        }
        div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) p {
            color: #ffffff !important;
        }
        div[data-testid="stChatMessageAvatarUser"] {
            display: none;
        }

        /* Assistant message: crisp white card */
        div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarAssistant"]) {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 16px;
            padding: 0.9rem 1.1rem;
            margin-bottom: 0.6rem;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        }
        div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarAssistant"]) p,
        div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarAssistant"]) li {
            color: #1e293b !important;
        }

        /* Sidebar buttons */
        section[data-testid="stSidebar"] .stButton > button {
            background-color: #ffffff !important;
            color: #1e293b !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 12px;
            text-align: left;
            padding: 0.55rem 0.85rem;
            font-size: 0.88rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            transition: all 0.15s ease;
        }
        section[data-testid="stSidebar"] .stButton > button:hover {
            background-color: #eef2ff !important;
            border-color: #6366f1 !important;
            color: #3730a3 !important;
        }

        /* Main welcome starter cards: force white background + wrapping text */
        .main .stButton > button {
            background-color: #ffffff !important;
            color: #1e293b !important;
            border: 1px solid #e2e8f0 !important;
            border-top: 3px solid #6366f1 !important;
            border-radius: 14px !important;
            padding: 1rem !important;
            text-align: left !important;
            white-space: normal !important;
            height: auto !important;
            min-height: 92px !important;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06) !important;
            transition: transform 0.15s ease, box-shadow 0.15s ease !important;
        }
        .main .stButton > button p {
            color: #1e293b !important;
            white-space: normal !important;
            line-height: 1.4 !important;
        }
        .main .stButton > button:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 18px rgba(79, 70, 229, 0.14) !important;
            border-color: #818cf8 !important;
        }

        /* Gradient welcome headline */
        .welcome-title {
            text-align: center;
            font-size: 2.15rem;
            font-weight: 700;
            margin-top: 10vh;
            margin-bottom: 0.4rem;
            background: linear-gradient(90deg, #059669 0%, #2563eb 50%, #7c3aed 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .welcome-subtitle {
            text-align: center;
            color: #475569;
            font-size: 0.98rem;
            margin-bottom: 2.2rem;
        }

        /* Soft status pill */
        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            font-size: 0.82rem;
            font-weight: 600;
            color: #065f46;
            padding: 6px 12px;
            border-radius: 999px;
            background-color: #d1fae5;
            border: 1px solid #a7f3d0;
        }
        .status-pill-off {
            color: #991b1b;
            background-color: #fee2e2;
            border: 1px solid #fecaca;
        }
        .dot-online {
            width: 8px; height: 8px; border-radius: 50%; background-color: #10b981;
        }
        .dot-offline {
            width: 8px; height: 8px; border-radius: 50%; background-color: #ef4444;
        }
    </style>
    """,
    unsafe_allow_html=True,
)



def check_backend() -> bool:
    try:
        res = requests.get(f"{BACKEND_URL}/health", timeout=2)
        return res.status_code == 200
    except requests.RequestException:
        return False


if "messages" not in st.session_state:
    st.session_state.messages = []

backend_online = check_backend()

# --- Sidebar ---
with st.sidebar:
    st.markdown("### 🌾 TN Schemes AI")

    if st.button("＋  New Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.markdown("")
    if backend_online:
        st.markdown(
            '<div class="status-pill"><span class="dot-online"></span>API Connected</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="status-pill status-pill-off"><span class="dot-offline"></span>API Offline</div>',
            unsafe_allow_html=True,
        )

    st.divider()
    st.caption("SUGGESTED QUERIES")
    examples = [
        "Which schemes are available in Coimbatore?",
        "Which department manages these schemes?",
        "Which schemes provide grants to farmers?",
    ]
    for ex in examples:
        if st.button(ex, key=f"side_{ex}", use_container_width=True):
            st.session_state["pending_question"] = ex

    st.divider()
    st.caption("Knowledge Graph • Neo4j + LangChain + LangSmith")

# --- Empty-State Welcome Screen ---
if not st.session_state.messages:
    st.markdown('<div class="welcome-title">What scheme can I help you find?</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="welcome-subtitle">Explore eligibility, districts, funding, and departments across Tamil Nadu government schemes.</div>',
        unsafe_allow_html=True,
    )

    cols = st.columns(3)
    starter_cards = [
        ("📍 By District", "Which schemes are available in Coimbatore?"),
        ("🏛️ By Department", "Which department manages these schemes?"),
        ("💰 By Benefit", "Which schemes provide grants to farmers?"),
    ]
    for col, (label, q) in zip(cols, starter_cards):
        with col:
            if st.button(f"{label}\n\n{q}", key=f"card_{label}", use_container_width=True):
                st.session_state["pending_question"] = q
                st.rerun()

# --- Render Chat History ---
for msg in st.session_state.messages:
    avatar = None if msg["role"] == "user" else "🌾"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("cypher_query"):
            with st.expander("View Cypher & Graph Context"):
                st.code(msg["cypher_query"], language="cypher")
                st.json(msg.get("context", []))

# --- Input & Backend Call ---
prompt = st.chat_input("Ask anything about Tamil Nadu schemes...")
if "pending_question" in st.session_state:
    prompt = st.session_state.pop("pending_question")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar="🌾"):
        with st.spinner("Searching knowledge graph..."):
            try:
                response = requests.post(
                    f"{BACKEND_URL}/ask",
                    json={"question": prompt},
                    timeout=60,
                )
                response.raise_for_status()
                data = response.json()

                answer = data.get("answer", "No answer returned.")
                cypher_query = data.get("cypher_query", "")
                context = data.get("context", [])

                st.markdown(answer)
                with st.expander("View Cypher & Graph Context"):
                    st.code(cypher_query, language="cypher")
                    st.json(context)

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": answer,
                        "cypher_query": cypher_query,
                        "context": context,
                    }
                )
            except requests.RequestException as exc:
                error_msg = f"Backend request failed: {exc}"
                st.error(error_msg)
                st.session_state.messages.append(
                    {"role": "assistant", "content": error_msg}
                )