"""
frontend/app.py — PDF RAG Chatbot Streamlit Frontend
=====================================================
Single flat file (no subfolders / relative imports) for clean Streamlit Cloud deployment.

Features:
  - Login / Register forms (calls /auth endpoints, stores JWT in session_state)
  - Sidebar: document manager (list + delete uploaded PDFs)
  - PDF upload widget (calls /pdf/upload)
  - Chat interface (calls /chat/ask, displays streamed answer + source citations)
"""

import time
from typing import Optional

import requests
import streamlit as st

# ─────────────────────────────────────────────────────────────────────────────
#  Configuration
# ─────────────────────────────────────────────────────────────────────────────

BACKEND_URL = "http://localhost:8000"  # Change when deploying

# Page config — must be first Streamlit call
st.set_page_config(
    page_title="PDF RAG Chatbot",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
#  Global CSS / Styling
# ─────────────────────────────────────────────────────────────────────────────

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=Outfit:wght@400;500;600;700;800&display=swap');

    /* ── Base & Typography ─────────────────────────────────────────────── */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    h1, h2, h3, h4, h5, h6, .header-card h1 {
        font-family: 'Outfit', sans-serif !important;
    }

    .stApp {
        background: #050507;
        min-height: 100vh;
    }

    /* ── Scrollbars ─────────────────────────────────────────────────────── */
    ::-webkit-scrollbar {
        width: 6px;
        height: 6px;
    }
    ::-webkit-scrollbar-track {
        background: #050507;
    }
    ::-webkit-scrollbar-thumb {
        background: #27272a;
        border-radius: 3px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: #3f3f46;
    }

    /* ── Sidebar ──────────────────────────────────────────────────────── */
    [data-testid="stSidebar"] {
        background: #09090b !important;
        border-right: 1px solid #1c1c24 !important;
    }

    [data-testid="stSidebar"] .stMarkdown h1,
    [data-testid="stSidebar"] .stMarkdown h2,
    [data-testid="stSidebar"] .stMarkdown h3 {
        color: #f4f4f5 !important;
        font-weight: 600 !important;
        letter-spacing: -0.02em;
    }

    /* ── Header card ──────────────────────────────────────────────────── */
    .header-card {
        background: #09090b;
        border: 1px solid #1c1c24;
        border-radius: 16px;
        padding: 24px 32px;
        margin-bottom: 24px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.4);
        position: relative;
        overflow: hidden;
    }

    .header-card::before {
        content: "";
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 2px;
        background: #e4e4e7;
    }

    .header-card h1 {
        color: #ffffff !important;
        font-size: 2.1rem !important;
        font-weight: 800 !important;
        margin: 0 !important;
        letter-spacing: -0.03em;
    }

    .header-card p {
        color: #a1a1aa !important;
        font-size: 0.92rem !important;
        margin: 6px 0 0 0 !important;
    }

    /* ── Auth container ───────────────────────────────────────────────── */
    .auth-container {
        max-width: 440px;
        margin: 60px auto;
        background: #09090b;
        border: 1px solid #1c1c24;
        border-radius: 20px;
        padding: 36px;
        box-shadow: 0 12px 40px rgba(0, 0, 0, 0.6);
    }

    /* ── Chat message bubbles ─────────────────────────────────────────── */
    .chat-user {
        background: #27272a;
        border: 1px solid #3f3f46;
        border-radius: 18px 18px 4px 18px;
        padding: 14px 18px;
        margin: 8px 0 16px 80px;
        color: #f4f4f5;
        font-size: 0.96rem;
        line-height: 1.6;
    }

    .chat-assistant {
        background: #09090b;
        border: 1px solid #1c1c24;
        border-left: 3px solid #71717a;
        border-radius: 18px 18px 18px 4px;
        padding: 14px 18px;
        margin: 8px 80px 16px 0;
        color: #f4f4f5;
        font-size: 0.96rem;
        line-height: 1.6;
    }

    .chat-label-user {
        text-align: right;
        font-family: 'Outfit', sans-serif;
        font-size: 0.78rem;
        color: #a1a1aa;
        font-weight: 600;
        margin-bottom: 4px;
        margin-right: 8px;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }

    .chat-label-bot {
        font-family: 'Outfit', sans-serif;
        font-size: 0.78rem;
        color: #71717a;
        font-weight: 600;
        margin-bottom: 4px;
        margin-left: 8px;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }

    /* ── Source citation cards ────────────────────────────────────────── */
    .source-card {
        background: #09090b;
        border: 1px solid #1c1c24;
        border-left: 3px solid #a1a1aa;
        border-radius: 10px;
        padding: 12px 14px;
        margin: 8px 0;
        font-size: 0.84rem;
        color: #d4d4d8;
        line-height: 1.6;
    }

    .source-label {
        font-family: 'Outfit', sans-serif;
        font-size: 0.75rem;
        font-weight: 700;
        color: #e4e4e7;
        margin-bottom: 4px;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }

    /* ── Document card in sidebar ─────────────────────────────────────── */
    .doc-card {
        background: #09090b;
        border: 1px solid #1c1c24;
        border-radius: 12px;
        padding: 10px 12px;
        margin: 8px 0;
        transition: all 0.2s ease;
    }

    .doc-card:hover {
        border-color: #3f3f46;
        background: #18181b;
        transform: translateY(-1px);
    }

    .doc-name {
        color: #f4f4f5;
        font-weight: 600;
        font-size: 0.85rem;
        word-break: break-all;
    }

    .doc-meta {
        color: #71717a;
        font-size: 0.72rem;
        margin-top: 4px;
    }

    /* ── Status badges ────────────────────────────────────────────────── */
    .badge-success {
        background: #18181b;
        border: 1px solid #27272a;
        color: #a1a1aa;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.72rem;
        font-weight: 600;
        font-family: 'Outfit', sans-serif;
    }

    .badge-info {
        background: #18181b;
        border: 1px solid #27272a;
        color: #f4f4f5;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.72rem;
        font-weight: 600;
        font-family: 'Outfit', sans-serif;
    }

    /* ── Inputs ───────────────────────────────────────────────────────── */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        background: #09090b !important;
        border: 1px solid #1c1c24 !important;
        color: #ffffff !important;
        border-radius: 10px !important;
        padding: 8px 12px !important;
        transition: all 0.2s ease !important;
    }

    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: #3f3f46 !important;
        box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.05) !important;
        background: #18181b !important;
    }

    /* ── Buttons ──────────────────────────────────────────────────────── */
    .stButton > button {
        background: #ffffff !important;
        color: #000000 !important;
        border: 1px solid #ffffff !important;
        border-radius: 10px !important;
        font-family: 'Outfit', sans-serif !important;
        font-weight: 600 !important;
        padding: 8px 20px !important;
        transition: all 0.2s ease !important;
        box-shadow: 0 4px 12px rgba(255, 255, 255, 0.05) !important;
    }

    .stButton > button:hover {
        background: #e4e4e7 !important;
        border-color: #e4e4e7 !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 16px rgba(255, 255, 255, 0.1) !important;
    }

    .stButton > button:active {
        transform: translateY(0) !important;
    }

    /* ── File uploader ────────────────────────────────────────────────── */
    [data-testid="stFileUploader"] {
        background: #09090b !important;
        border: 1.5px dashed #1c1c24 !important;
        border-radius: 12px !important;
        padding: 16px 12px !important;
        transition: all 0.2s ease !important;
    }

    [data-testid="stFileUploader"]:hover {
        border-color: #3f3f46 !important;
    }

    /* ── Tabs ─────────────────────────────────────────────────────────── */
    .stTabs [data-baseweb="tab"] {
        color: #71717a !important;
        font-family: 'Outfit', sans-serif !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
        padding: 10px 16px !important;
    }

    .stTabs [aria-selected="true"] {
        color: #ffffff !important;
        border-bottom: 2px solid #ffffff !important;
    }

    /* ── Divider ──────────────────────────────────────────────────────── */
    hr {
        border-color: #1c1c24 !important;
        margin: 20px 0 !important;
    }

    /* ── Spinner ──────────────────────────────────────────────────────── */
    .stSpinner > div {
        border-top-color: #ffffff !important;
    }

    /* Hide default Streamlit footer/header ───────────────────────────── */
    #MainMenu, footer, header {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ─────────────────────────────────────────────────────────────────────────────
#  Session State Initialization
# ─────────────────────────────────────────────────────────────────────────────

def init_session():
    defaults = {
        "token": None,
        "user": None,
        "chat_history": [],       # list of {"role": "user"|"assistant", "content": str, "sources": []}
        "documents": [],          # list of document dicts
        "active_doc_id": None,    # restrict chat to one doc (None = all docs)
        "last_doc_refresh": 0.0,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


init_session()


# ─────────────────────────────────────────────────────────────────────────────
#  API Client helpers
# ─────────────────────────────────────────────────────────────────────────────

def _headers() -> dict:
    token = st.session_state.get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def api_register(username: str, email: str, password: str):
    return requests.post(
        f"{BACKEND_URL}/auth/register",
        json={"username": username, "email": email, "password": password},
        timeout=15,
    )


def api_login(username: str, password: str):
    return requests.post(
        f"{BACKEND_URL}/auth/login",
        json={"username": username, "password": password},
        timeout=15,
    )


def api_me():
    return requests.get(f"{BACKEND_URL}/auth/me", headers=_headers(), timeout=10)


def api_upload(file_bytes: bytes, filename: str):
    return requests.post(
        f"{BACKEND_URL}/pdf/upload",
        files={"file": (filename, file_bytes, "application/pdf")},
        headers=_headers(),
        timeout=120,  # ingestion can take time
    )


def api_list_docs():
    return requests.get(f"{BACKEND_URL}/pdf/list", headers=_headers(), timeout=10)


def api_delete_doc(doc_id: int):
    return requests.delete(
        f"{BACKEND_URL}/pdf/{doc_id}", headers=_headers(), timeout=20
    )


def api_chat(question: str, document_id: Optional[int] = None):
    payload = {"question": question}
    if document_id is not None:
        payload["document_id"] = document_id
    return requests.post(
        f"{BACKEND_URL}/chat/ask",
        json=payload,
        headers=_headers(),
        timeout=60,
    )


# ─────────────────────────────────────────────────────────────────────────────
#  Helper: refresh document list
# ─────────────────────────────────────────────────────────────────────────────

def refresh_documents():
    resp = api_list_docs()
    if resp.status_code == 200:
        st.session_state["documents"] = resp.json().get("documents", [])
        st.session_state["last_doc_refresh"] = time.time()


# ─────────────────────────────────────────────────────────────────────────────
#  Page: Authentication (Login / Register)
# ─────────────────────────────────────────────────────────────────────────────

def page_auth():
    # Centered hero
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown(
            """
            <div style='text-align:center; padding: 32px 0 16px 0;'>
                <div style='font-size: 4rem;'>📄</div>
                <h1 style='color:#f8fafc; font-size:2.2rem; font-weight:700; margin:8px 0 4px 0;'>
                    PDF RAG Chatbot
                </h1>
                <p style='color:#94a3b8; font-size:1rem;'>
                    Upload PDFs · Ask Questions · Get Grounded Answers
                </p>
                <p style='color:#64748b; font-size:0.85rem; margin-top: 4px;'>
                    Powered by Groq · LangChain · ChromaDB · HuggingFace
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        tab_login, tab_register = st.tabs(["🔑  Login", "✨  Register"])

        # ── Login tab ──────────────────────────────────────────────────
        with tab_login:
            st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
            with st.form("login_form", clear_on_submit=False):
                username = st.text_input("Username", placeholder="your_username", key="login_user")
                password = st.text_input("Password", type="password", placeholder="••••••••", key="login_pass")
                submitted = st.form_submit_button("Login", use_container_width=True)

            if submitted:
                if not username or not password:
                    st.error("Please fill in all fields.")
                else:
                    with st.spinner("Authenticating..."):
                        try:
                            resp = api_login(username, password)
                            if resp.status_code == 200:
                                data = resp.json()
                                st.session_state["token"] = data["access_token"]
                                # Fetch user profile
                                me_resp = api_me()
                                if me_resp.status_code == 200:
                                    st.session_state["user"] = me_resp.json()
                                refresh_documents()
                                st.success("✅ Logged in successfully!")
                                st.rerun()
                            else:
                                detail = resp.json().get("detail", "Login failed.")
                                st.error(f"❌ {detail}")
                        except requests.exceptions.ConnectionError:
                            st.error("❌ Cannot reach backend. Is it running on port 8000?")
                        except Exception as e:
                            st.error(f"❌ Error: {e}")

        # ── Register tab ───────────────────────────────────────────────
        with tab_register:
            st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
            with st.form("register_form", clear_on_submit=True):
                new_username = st.text_input("Username", placeholder="choose_a_username", key="reg_user")
                new_email = st.text_input("Email", placeholder="you@example.com", key="reg_email")
                new_password = st.text_input("Password", type="password", placeholder="••••••••", key="reg_pass")
                new_password2 = st.text_input("Confirm Password", type="password", placeholder="••••••••", key="reg_pass2")
                submitted_reg = st.form_submit_button("Create Account", use_container_width=True)

            if submitted_reg:
                if not all([new_username, new_email, new_password, new_password2]):
                    st.error("Please fill in all fields.")
                elif new_password != new_password2:
                    st.error("Passwords do not match.")
                elif len(new_password) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    with st.spinner("Creating account..."):
                        try:
                            resp = api_register(new_username, new_email, new_password)
                            if resp.status_code == 201:
                                st.success("✅ Account created! Please log in.")
                            else:
                                detail = resp.json().get("detail", "Registration failed.")
                                st.error(f"❌ {detail}")
                        except requests.exceptions.ConnectionError:
                            st.error("❌ Cannot reach backend. Is it running on port 8000?")
                        except Exception as e:
                            st.error(f"❌ Error: {e}")


# ─────────────────────────────────────────────────────────────────────────────
#  Sidebar: Document Manager
# ─────────────────────────────────────────────────────────────────────────────

def render_sidebar():
    user = st.session_state.get("user", {})
    docs = st.session_state.get("documents", [])

    with st.sidebar:
        # ── User card ──────────────────────────────────────────────────
        st.markdown(
            f"""
            <div style='
                background: linear-gradient(135deg, rgba(139,92,246,0.2), rgba(59,130,246,0.2));
                border: 1px solid rgba(139,92,246,0.4);
                border-radius: 12px;
                padding: 14px 16px;
                margin-bottom: 16px;
            '>
                <div style='font-size:1.4rem;'>👤</div>
                <div style='color:#f1f5f9; font-weight:600; font-size:0.95rem;'>{user.get("username", "")}</div>
                <div style='color:#64748b; font-size:0.78rem;'>{user.get("email", "")}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # ── Logout ─────────────────────────────────────────────────────
        if st.button("🚪 Logout", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

        st.markdown("---")

        # ── PDF Upload ─────────────────────────────────────────────────
        st.markdown("### 📤 Upload PDF")
        uploaded_file = st.file_uploader(
            "Choose a PDF file",
            type=["pdf"],
            help="Max 50 MB",
            key="sidebar_uploader",
            label_visibility="collapsed",
        )

        if uploaded_file:
            if st.button("⬆️ Ingest PDF", use_container_width=True):
                with st.spinner(f"Processing '{uploaded_file.name}'..."):
                    resp = api_upload(uploaded_file.getvalue(), uploaded_file.name)
                    if resp.status_code == 201:
                        data = resp.json()
                        st.success(
                            f"✅ **{data['original_filename']}** ingested\n\n"
                            f"📦 {data['chunk_count']} chunks stored"
                        )
                        refresh_documents()
                        st.rerun()
                    else:
                        detail = resp.json().get("detail", "Upload failed.")
                        st.error(f"❌ {detail}")

        st.markdown("---")

        # ── Document list ──────────────────────────────────────────────
        st.markdown("### 📚 Your Documents")

        col_ref, col_cnt = st.columns([3, 1])
        with col_ref:
            if st.button("🔄 Refresh", use_container_width=True):
                refresh_documents()
                st.rerun()
        with col_cnt:
            st.markdown(
                f"<span class='badge-info'>{len(docs)}</span>",
                unsafe_allow_html=True,
            )

        if not docs:
            st.markdown(
                "<p style='color:#64748b; font-size:0.85rem; text-align:center; margin-top:16px;'>"
                "No documents yet.<br>Upload a PDF above.</p>",
                unsafe_allow_html=True,
            )
        else:
            # Filter selector: all docs or specific doc
            doc_options = {"All Documents": None}
            for d in docs:
                doc_options[f"📄 {d['original_filename']}"] = d["id"]

            selected_label = st.selectbox(
                "Chat scope:",
                options=list(doc_options.keys()),
                key="doc_scope_selector",
            )
            st.session_state["active_doc_id"] = doc_options[selected_label]

            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

            for doc in docs:
                with st.container():
                    st.markdown(
                        f"""
                        <div class='doc-card'>
                            <div class='doc-name'>📄 {doc['original_filename']}</div>
                            <div class='doc-meta'>
                                {doc['chunk_count']} chunks &nbsp;·&nbsp;
                                {doc['uploaded_at'][:10]}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button(
                        f"🗑️ Delete",
                        key=f"del_{doc['id']}",
                        use_container_width=True,
                    ):
                        with st.spinner("Deleting..."):
                            resp = api_delete_doc(doc["id"])
                            if resp.status_code == 200:
                                # Reset active doc if we deleted it
                                if st.session_state.get("active_doc_id") == doc["id"]:
                                    st.session_state["active_doc_id"] = None
                                refresh_documents()
                                st.rerun()
                            else:
                                st.error("Failed to delete document.")


# ─────────────────────────────────────────────────────────────────────────────
#  Main Chat Page
# ─────────────────────────────────────────────────────────────────────────────

def page_chat():
    # ── Header ────────────────────────────────────────────────────────────────
    docs = st.session_state.get("documents", [])
    active_doc_id = st.session_state.get("active_doc_id")

    # Find active doc name if filtering
    active_doc_name = "All Documents"
    if active_doc_id is not None:
        for d in docs:
            if d["id"] == active_doc_id:
                active_doc_name = d["original_filename"]
                break

    st.markdown(
        f"""
        <div class='header-card'>
            <h1>📄 PDF RAG Chatbot</h1>
            <p>
                Asking about:
                <span style='color:#c4b5fd; font-weight:600;'>{active_doc_name}</span>
                &nbsp;·&nbsp;
                <span style='color:#64748b;'>{len(docs)} document(s) uploaded</span>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── No documents warning ────────────────────────────────────────────────
    if not docs:
        st.info(
            "👈 **Upload a PDF** from the sidebar to get started. "
            "Once ingested, you can ask questions about its contents.",
            icon="📤",
        )

    # ── Chat history display ───────────────────────────────────────────────
    chat_history = st.session_state.get("chat_history", [])

    chat_container = st.container()
    with chat_container:
        if not chat_history:
            st.markdown(
                """
                <div style='
                    text-align: center;
                    padding: 60px 20px;
                    color: #475569;
                '>
                    <div style='font-size: 3rem; margin-bottom: 16px;'>💬</div>
                    <p style='font-size: 1.1rem; font-weight: 500; color: #64748b;'>
                        Ask anything about your uploaded PDFs
                    </p>
                    <p style='font-size: 0.9rem;'>
                        e.g. "Summarize the document", "What are the key findings?", "Explain section 3"
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            for msg in chat_history:
                role = msg["role"]
                content = msg["content"]
                sources = msg.get("sources", [])

                if role == "user":
                    st.markdown(
                        f"<div class='chat-label-user'>You</div>"
                        f"<div class='chat-user'>{content}</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"<div class='chat-label-bot'>🤖 Assistant · Groq llama-3.3-70b</div>"
                        f"<div class='chat-assistant'>{content}</div>",
                        unsafe_allow_html=True,
                    )
                    # Source citations
                    if sources:
                        with st.expander(f"📎 {len(sources)} source chunk(s)", expanded=False):
                            for i, src in enumerate(sources, 1):
                                page_info = f" · Page {src['page']}" if src.get("page") else ""
                                st.markdown(
                                    f"""
                                    <div class='source-card'>
                                        <div class='source-label'>
                                            Source {i} — {src.get("source", "Unknown")}{page_info}
                                        </div>
                                        {src.get("content", "")[:400]}{"..." if len(src.get("content","")) > 400 else ""}
                                    </div>
                                    """,
                                    unsafe_allow_html=True,
                                )

    # ── Chat input & submit ────────────────────────────────────────────────
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    with st.form("chat_form", clear_on_submit=True):
        col_input, col_btn = st.columns([5, 1])
        with col_input:
            question = st.text_input(
                "Ask a question",
                placeholder="Type your question here and press Ask…",
                label_visibility="collapsed",
                key="chat_input",
            )
        with col_btn:
            submit_chat = st.form_submit_button("Ask ✨", use_container_width=True)

    if submit_chat and question.strip():
        # Add user message immediately
        st.session_state["chat_history"].append(
            {"role": "user", "content": question.strip(), "sources": []}
        )

        with st.spinner("🤔 Thinking…"):
            try:
                resp = api_chat(
                    question=question.strip(),
                    document_id=st.session_state.get("active_doc_id"),
                )
                if resp.status_code == 200:
                    data = resp.json()
                    st.session_state["chat_history"].append(
                        {
                            "role": "assistant",
                            "content": data.get("answer", "No answer returned."),
                            "sources": data.get("sources", []),
                        }
                    )
                else:
                    detail = resp.json().get("detail", "Query failed.")
                    st.session_state["chat_history"].append(
                        {"role": "assistant", "content": f"❌ Error: {detail}", "sources": []}
                    )
            except requests.exceptions.ConnectionError:
                st.session_state["chat_history"].append(
                    {
                        "role": "assistant",
                        "content": "❌ Cannot reach backend. Is it running on port 8000?",
                        "sources": [],
                    }
                )
            except Exception as e:
                st.session_state["chat_history"].append(
                    {"role": "assistant", "content": f"❌ Unexpected error: {e}", "sources": []}
                )

        st.rerun()

    # ── Clear chat ─────────────────────────────────────────────────────────
    if chat_history:
        if st.button("🗑️ Clear Chat History", use_container_width=False):
            st.session_state["chat_history"] = []
            st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
#  App Entry Point
# ─────────────────────────────────────────────────────────────────────────────

def main():
    token = st.session_state.get("token")

    if not token:
        # Not logged in → show auth page
        page_auth()
    else:
        # Logged in → render sidebar + chat
        render_sidebar()
        page_chat()


if __name__ == "__main__":
    main()
else:
    # Streamlit always runs the module, so call main() at import time
    main()
