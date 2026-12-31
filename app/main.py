import os
import sys
import logging

# ==========================================
# PROJECT PATH
# ==========================================

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# ==========================================
# IMPORTS
# ==========================================

import streamlit as st
import chromadb

from app.database.queries import (
    create_tables,
    create_chat,
    get_chats,
    get_chat_messages,
    add_chat,
    clear_chat,
    get_documents,
    delete_chat,
    delete_empty_chats
)

from app.services.rag import (
    retrieve_chunks,
    generate_answer
)

from scripts.ingest import (
    add_pdf_to_database,
    delete_pdf_from_database
)


# ==========================================
# LOGGING
# ==========================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="NC TenderDesk | Tender Intelligence",
    page_icon="📁",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# DATABASE
# ==========================================

create_tables()

database = chromadb.PersistentClient(
    path="database"
)

collection = database.get_or_create_collection(
    name="bidscope_documents"
)


# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>
/* ---------- Page ---------- */
.stApp, [data-testid="stHeader"], [data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] { background: #101916 !important; }
[data-testid="stHeader"] * { color: #E8F0EA; }
[data-testid="stMainBlockContainer"] { max-width: 1000px; padding-top: 4rem; padding-bottom: 7rem; }
.stApp p, .stApp li, .stApp label { color: #EDF3EF; }
.stApp h1, .stApp h2, .stApp h3 { color: #FFFFFF; }
[data-testid="stCaptionContainer"] p { color: #A9BDB0 !important; }
.small-label { color: #4ADE95 !important; font-size: 12px; font-weight: 700; letter-spacing: 2px; }
hr { border-color: #2C4034 !important; }

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] { background: #16231C !important; border-right: 1px solid #2C4034; }

/* ---------- Buttons ---------- */
.stButton button {
    min-height: 40px; border-radius: 10px; font-weight: 600;
    background: #213229; border: 1px solid #35503F; color: #FFFFFF;
}
.stButton button p { color: #FFFFFF !important; }
.stButton button:hover { background: #2B4636; border-color: #4ADE95; }
.stButton button[kind="primary"] { background: #0B7A45; border-color: #2FBF77; }
.stButton button[kind="primary"]:hover { background: #096538; }

/* Conversation list: left-aligned, one line each */
[class*="st-key-chat_"] button { justify-content: flex-start; text-align: left; }
[class*="st-key-chat_"] button div { min-width: 0; }
[class*="st-key-chat_"] button p { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
[class*="st-key-delete_chat_"] button { background: transparent; border-color: transparent; }

/* ---------- Expanders (single border) ---------- */
[data-testid="stExpander"] details { background: #1A2920; border: 1px solid #2C4034; border-radius: 10px; }
[data-testid="stExpander"] summary:hover * { color: #4ADE95 !important; }

/* ---------- Chat bubbles ---------- */
[data-testid="stChatMessage"] {
    width: fit-content; max-width: 85%; padding: 14px 18px; gap: 12px;
    border-radius: 4px 18px 18px 18px;
    background: #1D2B23; border: 1px solid #33493B;
}
[class*="st-key-user_msg"] [data-testid="stChatMessage"] {
    flex-direction: row-reverse; max-width: 70%;
    margin-left: auto; align-self: flex-end;
    border-radius: 18px 4px 18px 18px;
    background: #145C3A; border-color: #1F7A4F;
}
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { color: #FFFFFF; line-height: 1.65; }
[data-testid="stChatMessage"] a { color: #6EE7AE; }
[data-testid="stChatMessage"] th { background: #294333; color: #FFFFFF; }
[data-testid="stChatMessage"] td { color: #FFFFFF; }

/* ---------- Chat input ---------- */
[data-testid="stChatInput"] > div { background: #1A2920 !important; border: 1px solid #39734F !important; border-radius: 16px; }
[data-testid="stChatInput"] [data-baseweb] { background: transparent !important; border: none !important; }
[data-testid="stChatInput"] textarea { color: #FFFFFF !important; }
[data-testid="stChatInput"] textarea::placeholder { color: #A9BDB0 !important; }

/* ---------- Welcome card ---------- */
.hero-card { background: #183C28; border: 1px solid #397B50; border-radius: 18px; padding: 32px; margin-bottom: 24px; }

/* ---------- Search bar: plus and arrow ---------- */
[data-testid="stChatInput"] button {
    background: #0FA35C !important; border: 1px solid #6EE7AE !important;
    border-radius: 50% !important; opacity: 1 !important;
    min-width: 36px; min-height: 36px;
}
[data-testid="stChatInput"] button * { color: #FFFFFF !important; }
[data-testid="stChatInput"] button:hover { background: #0B7A45 !important; }
[data-testid="stChatInput"] button:disabled { background: #2F5A43 !important; border-color: #4F7D64 !important; }

/* ---------- Warning / confirm message ---------- */
[data-testid="stAlertContainer"] { background: #3A2E12 !important; border: 1px solid #D9A93A; border-radius: 10px; }
[data-testid="stAlertContainer"] p { color: #FFE9B0 !important; }

/* Red button for confirming a delete */
[class*="st-key-confirm_"] button[kind="primary"] { background: #B3362F; border-color: #E5675F; }
[class*="st-key-confirm_"] button[kind="primary"]:hover { background: #932B25; border-color: #FF8A82; }

/* ---------- Page gradient ---------- */
.stApp {
    background:
        radial-gradient(ellipse 70% 75% at 100% 0%, #184E32 0%, transparent 100%),
        radial-gradient(ellipse 65% 70% at 25% 105%, #123A28 0%, transparent 100%),
        #0B120F !important;
    background-attachment: fixed !important;
}
[data-testid="stAppViewContainer"], [data-testid="stMain"],
[data-testid="stBottom"], [data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] { background: transparent !important; }
[data-testid="stBottom"] { background: linear-gradient(transparent, #0C1511 35%) !important; }
[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stSidebar"] { background: rgba(8, 20, 14, 0.92) !important; }

/* ---------- Delete icon ---------- */
[class*="st-key-delete_chat_"] button span { color: #A9BDB0 !important; }
[class*="st-key-delete_chat_"] button:hover { background: #4A201E; border-color: #E5675F; }
[class*="st-key-delete_chat_"] button:hover span { color: #FF8A82 !important; }

[data-testid="stChatMessageAvatarUser"],
[data-testid="stChatMessageAvatarAssistant"] { display: none !important; }
</style>
""", unsafe_allow_html=True)


# ==========================================
# SESSION STATE
# ==========================================

if "active_chat_id" not in st.session_state:

    existing_chats = get_chats()

    if existing_chats:
        st.session_state.active_chat_id = existing_chats[0][0]
    else:
        st.session_state.active_chat_id = create_chat()

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None

if "confirm_delete_file_id" not in st.session_state:
    st.session_state.confirm_delete_file_id = None

if "document_notice" not in st.session_state:
    st.session_state.document_notice = None

if "delete_chat_confirmation" not in st.session_state:
    st.session_state.delete_chat_confirmation = None


# ==========================================
# NOTIFICATIONS
# ==========================================

if st.session_state.document_notice:

    st.toast(
        st.session_state.document_notice,
        icon="📄"
    )

    st.session_state.document_notice = None


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    # BUILT-IN NC TENDER DESK BRANDING

    # st.markdown("""
    # <div class="brand-container">

    #     <div class="brand-row">

    #         <div class="brand-symbol">B</div>

    #         <div>
    #             <div class="brand-name">NC TenderDesk</div>
    #             <div class="brand-subtitle">
    #                 TENDER INTELLIGENCE
    #             </div>
    #         </div>

    #     </div>

    #     <div class="brand-description">
    #         Intelligent document analysis
    #         for better tender decisions.
    #     </div>

    # </div>
    # """, unsafe_allow_html=True)

    # NEW CHAT BUTTON

    # if st.button(
    #     "＋  New Chat",
    #     type="primary",
    #     use_container_width=True,
    #     key="sidebar_new_chat"
    # ):

    #     current_messages = get_chat_messages(
    #         st.session_state.active_chat_id
    #     )

    #     if current_messages:
    #         st.session_state.active_chat_id = create_chat()

    #     st.session_state.pending_question = None
    #     st.session_state.delete_chat_confirmation = None

    #     st.rerun()

    # CONVERSATION HISTORY

    st.markdown("### 💬 Conversations")

    chats = get_chats()

    if chats:

        for chat in chats:

            chat_id = chat[0]
            title = chat[1] or "New Chat"

            col1, col2 = st.columns([5, 1], vertical_alignment="center")

            with col1:

                is_active = chat_id == st.session_state.active_chat_id

                if st.button(
                    title,
                    key=f"chat_{chat_id}",
                    type="primary" if is_active else "secondary",
                    use_container_width=True
                ):

                    st.session_state.active_chat_id = chat_id
                    st.session_state.pending_question = None
                    st.session_state.delete_chat_confirmation = None

                    st.rerun()

            with col2:

                if st.button(
                    "",
                    icon=":material/delete:",
                    key=f"delete_chat_{chat_id}",
                    help="Delete conversation"
                ):

                    st.session_state.delete_chat_confirmation = chat_id
                    st.rerun()

            if st.session_state.delete_chat_confirmation == chat_id:

                st.warning(f"Delete '{title}' permanently?")

                confirm_col, cancel_col = st.columns(2)

                with confirm_col:

                    if st.button(
                        "Delete",
                        key=f"confirm_chat_{chat_id}",
                        type="primary",
                        use_container_width=True
                    ):

                        delete_chat(chat_id)

                        remaining_chats = get_chats()

                        if st.session_state.active_chat_id == chat_id:

                            if remaining_chats:
                                st.session_state.active_chat_id = remaining_chats[0][0]
                            else:
                                st.session_state.active_chat_id = create_chat()

                        st.session_state.delete_chat_confirmation = None
                        st.session_state.pending_question = None

                        st.rerun()

                with cancel_col:

                    if st.button(
                        "Cancel",
                        key=f"cancel_chat_{chat_id}",
                        use_container_width=True
                    ):

                        st.session_state.delete_chat_confirmation = None
                        st.rerun()

    else:

        st.caption("Your conversations will appear here.")

    st.divider()

    # DOCUMENT LIBRARY

    with st.expander("📚 Document Library"):

        documents = get_documents()

        st.metric(
            "Uploaded Documents",
            len(documents)
        )

        if documents:

            for document in documents:

                file_name = document[1]
                file_id = document[2]

                st.markdown(f"📄 **{file_name}**")

                if st.button(
                    "Delete document",
                    key=f"delete_{file_id}",
                    use_container_width=True
                ):

                    st.session_state.confirm_delete_file_id = file_id
                    st.rerun()

                if st.session_state.confirm_delete_file_id == file_id:

                    st.warning(
                        f"Delete {file_name} and its stored chunks?"
                    )

                    confirm_col, cancel_col = st.columns(2)

                    with confirm_col:

                        if st.button(
                            "Confirm",
                            key=f"confirm_{file_id}",
                            type="primary",
                            use_container_width=True
                        ):

                            try:

                                with st.spinner("Deleting document..."):

                                    deleted_chunks = delete_pdf_from_database(
                                        file_id
                                    )

                                st.session_state.document_notice = (
                                    f"{file_name} deleted. "
                                    f"{deleted_chunks} chunks removed."
                                )

                                st.session_state.confirm_delete_file_id = None

                                st.rerun()

                            except Exception as error:

                                st.error(
                                    f"Could not delete document: {error}"
                                )

                                logger.exception(
                                    "Document deletion failed"
                                )

                    with cancel_col:

                        if st.button(
                            "Cancel",
                            key=f"cancel_{file_id}",
                            use_container_width=True
                        ):

                            st.session_state.confirm_delete_file_id = None
                            st.rerun()

                st.divider()

        else:

            st.info("No documents uploaded yet.")

    # ADVANCED DETAILS

    with st.expander("⚙️ Advanced Details"):

        st.metric(
            "Total Chunks",
            collection.count()
        )

        st.caption("Text chunks stored in ChromaDB.")

    # CHAT MANAGEMENT

    with st.expander("🧹 Chat Management"):

        if st.button(
            "Remove Empty Chats",
            use_container_width=True
        ):

            removed_ids = delete_empty_chats()

            if st.session_state.active_chat_id in removed_ids:

                remaining_chats = get_chats()

                if remaining_chats:
                    st.session_state.active_chat_id = remaining_chats[0][0]
                else:
                    st.session_state.active_chat_id = create_chat()

            st.session_state.pending_question = None
            st.session_state.delete_chat_confirmation = None

            st.rerun()

    st.divider()

    st.caption("NC TenderDesk · Tender Intelligence")


# ==========================================
# MAIN HEADER
# ==========================================

header_col1, header_col2 = st.columns([3, 2], vertical_alignment="center")

with header_col1:

    st.image(
        os.path.join(PROJECT_ROOT, "assets", "logo_transparent.png"),
        width=520
    )

with header_col2:

    new_col, clear_col = st.columns(2)

    with new_col:

        if st.button(
            "＋  New Chat",
            type="primary",
            use_container_width=True,
            key="sidebar_new_chat"
        ):

            current_messages = get_chat_messages(
                st.session_state.active_chat_id
            )

            if current_messages:
                st.session_state.active_chat_id = create_chat()

            st.session_state.pending_question = None
            st.session_state.delete_chat_confirmation = None

            st.rerun()

    with clear_col:

        if st.button(
            "🗑️ Clear Chat",
            use_container_width=True
        ):

            clear_chat(st.session_state.active_chat_id)

            st.session_state.pending_question = None

            st.rerun()


st.divider()


# ==========================================
# LOAD CURRENT CHAT
# ==========================================

active_chat_id = st.session_state.active_chat_id

chat_messages = get_chat_messages(active_chat_id)


# ==========================================
# WELCOME DASHBOARD
# ==========================================

if not chat_messages:

    st.markdown(
        '<div class="hero-card">'
        '<h2>Welcome to NC TenderDesk</h2>'
        '<p>Analyse tender documents, discover commercial details, '
        'identify requirements and find answers with AI.</p>'
        '</div>',
        unsafe_allow_html=True
    )

    st.subheader("What would you like to do?")

    st.caption(
        "Choose a starting point or ask a question below."
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        with st.container(border=True):

            st.markdown("### 📑")
            st.markdown("**Understand requirements**")

            st.caption(
                "Explore important clauses and tender conditions."
            )

            if st.button(
                "Explore requirements",
                key="suggest_1",
                use_container_width=True
            ):

                st.session_state.pending_question = (
                    "Explain an important requirement from my uploaded tender documents."
                )

                st.rerun()

    with col2:

        with st.container(border=True):

            st.markdown("### 💰")
            st.markdown("**Review commercial details**")

            st.caption(
                "Find prices, quantities, taxes and totals."
            )

            if st.button(
                "Review pricing",
                key="suggest_2",
                use_container_width=True
            ):

                st.session_state.pending_question = (
                    "Summarise the pricing, quantities and totals in my uploaded tender documents."
                )

                st.rerun()

    with col3:

        with st.container(border=True):

            st.markdown("### 🔍")
            st.markdown("**Find tender information**")

            st.caption(
                "Search for specific terms and document details."
            )

            if st.button(
                "Find information",
                key="suggest_3",
                use_container_width=True
            ):

                st.session_state.pending_question = (
                    "Find important terms and definitions in my uploaded tender documents."
                )

                st.rerun()


# ==========================================
# DISPLAY CHAT HISTORY
# ==========================================

for index, message in enumerate(chat_messages):

    role = message[0]
    content = message[1]

    if role in ("user", "assistant"):

        with st.container(key=f"{role}_msg_{index}"):

            with st.chat_message(role):

                st.markdown(content)


# ==========================================
# CHAT INPUT
# ==========================================

chat_submission = st.chat_input(
    "Ask NC TenderDesk about your tender documents...",
    accept_file="multiple",
    file_type=["pdf", "docx", "xlsx", "xls", "csv", "txt",
               "png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff"]
)


# ==========================================
# QUESTION AND FILES
# ==========================================

question = None
uploaded_files = []

if chat_submission is not None:

    question = chat_submission.text
    uploaded_files = chat_submission.files


# ==========================================
# SUGGESTED QUESTIONS
# ==========================================

if st.session_state.pending_question:

    question = st.session_state.pending_question
    st.session_state.pending_question = None


# ==========================================
# PROCESS PDF UPLOADS
# ==========================================

if uploaded_files:

    for uploaded_file in uploaded_files:

        try:

            with st.spinner(
                f"Processing {uploaded_file.name}..."
            ):

                chunks_added = add_pdf_to_database(
                    uploaded_file.name,
                    uploaded_file.getvalue()
                )

            st.toast(
                f"{uploaded_file.name} uploaded successfully. "
                f"{chunks_added} chunks stored.",
                icon="📄"
            )

        except Exception as error:

            st.error(
                f"Could not process {uploaded_file.name}: {error}"
            )

            logger.exception("PDF upload failed")

    if not question:
        st.rerun()


# ==========================================
# PROCESS QUESTION
# ==========================================

if question:

    with st.container(key="user_msg_new"):

        with st.chat_message("user"):

            st.markdown(question)

    with st.chat_message("assistant"):

        try:

            with st.spinner(
                "Searching your tender documents..."
            ):

                chunks = retrieve_chunks(question)

                if not chunks:

                    answer = (
                        "I couldn't find relevant information "
                        "in your uploaded tender documents."
                    )

                    sources = []

                else:

                    answer = generate_answer(
                        question,
                        chunks
                    )

                    sources = []

                    for chunk in chunks:

                        source = chunk.get(
                            "source",
                            "Unknown document"
                        )

                        page = chunk.get(
                            "page",
                            "Unknown"
                        )

                        label = f"Page {page}" if isinstance(page, int) else page
                        citation = f"{source} — {label}"

                        if citation not in sources:
                            sources.append(citation)

                    

            st.markdown(answer)

            add_chat(
                st.session_state.active_chat_id,
                question,
                answer
            )

        except Exception:

            st.error(
                "Something went wrong while generating "
                "your answer. Please check your connection "
                "and API settings."
            )

            logger.exception(
                "Error while generating NC TenderDesk AI response"
            )