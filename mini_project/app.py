import os
import streamlit as st

from rag.config import DOCS_DIR, INDEX_DIR, LLM_PROVIDER, MIN_SIMILARITY, TOP_K
from rag.generator import NOT_FOUND_MSG, ask_llm, build_messages, generate_quiz
from rag.indexer import build_index
from rag.retriever import HybridRetriever

st.set_page_config(page_title="DocMate", page_icon="📚", layout="wide")
st.title("📚 DocMate — Course PDF Assistant")


@st.cache_resource
def get_retriever() -> HybridRetriever:
    """Load and cache the HybridRetriever across reruns."""
    return HybridRetriever(INDEX_DIR)


def index_exists() -> bool:
    return (
        os.path.exists(os.path.join(INDEX_DIR, "faiss.index"))
        and os.path.exists(os.path.join(INDEX_DIR, "chunks.json"))
    )


def format_chat_markdown(messages: list[dict]) -> str:
    """Format the chat history and sources as a Markdown document."""
    lines = ["# DocMate Chat History\n"]
    for msg in messages:
        role = "User" if msg["role"] == "user" else "DocMate"
        lines.append(f"## {role}\n\n{msg['content']}\n")
        if msg.get("sources"):
            lines.append("**Sources:**\n")
            for i, src in enumerate(msg["sources"], start=1):
                lines.append(f"- [{i}] {src['source']}, Page {src['page']}")
            lines.append("")
    return "\n".join(lines)


# --- Sidebar ---
with st.sidebar:
    st.header("Documents & Settings")

    uploaded_files = st.file_uploader(
        "Upload course PDFs",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if st.button("Build index", type="primary"):
        if uploaded_files:
            os.makedirs(DOCS_DIR, exist_ok=True)
            for uf in uploaded_files:
                safe_name = os.path.basename(uf.name)
                dest = os.path.join(DOCS_DIR, safe_name)
                with open(dest, "wb") as f:
                    f.write(uf.getbuffer())

        try:
            with st.spinner("Building search index..."):
                n_chunks, dim = build_index(DOCS_DIR, INDEX_DIR)
            get_retriever.clear()
            st.success(f"Indexed {n_chunks} chunks (dimension {dim}).")
        except Exception as exc:
            st.error(f"Could not build index: {exc}")

    st.subheader("PDFs in docs/")
    pdfs = []
    if os.path.isdir(DOCS_DIR):
        pdfs = sorted(f for f in os.listdir(DOCS_DIR) if f.lower().endswith(".pdf"))
        if pdfs:
            for pdf in pdfs:
                st.write(f"- {pdf}")
        else:
            st.caption("No PDFs found in docs/.")
    else:
        st.caption("docs/ folder does not exist yet.")

    selected_pdf = st.selectbox(
        "Filter by document",
        options=["All documents"] + pdfs,
    )

    st.divider()
    top_k = st.slider("Chunks to retrieve (k)", min_value=2, max_value=8, value=TOP_K)
    default_idx = 0 if LLM_PROVIDER.lower() == "ollama" else 1
    provider = st.radio("LLM Provider", options=["ollama", "groq"], index=default_idx)
    language = st.radio("Answer in", options=["English", "Tamil"], index=0)

    if st.session_state.get("messages"):
        st.divider()
        st.download_button(
            label="Download chat",
            data=format_chat_markdown(st.session_state.messages),
            file_name="docmate_chat.md",
            mime="text/markdown",
        )


# --- Main Chat Area ---
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("Sources"):
                for i, src in enumerate(msg["sources"], start=1):
                    preview = src["text"][:300].replace("\n", " ")
                    st.markdown(f"**[{i}] {src['source']} — Page {src['page']}**")
                    st.caption(preview)

if not index_exists():
    st.info("No index found yet. Please upload PDFs in the sidebar and click **Build index**.")

prompt = st.chat_input("Ask a question about your course PDFs...")
if prompt:
    if not index_exists():
        st.warning("Please upload PDFs and build the index first.")
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            try:
                retriever = get_retriever()
                source_filter = None if selected_pdf == "All documents" else selected_pdf
                hits = retriever.search(prompt, k=top_k, source_filter=source_filter)

                if not hits or max(h["similarity"] for h in hits) < MIN_SIMILARITY:
                    reply = NOT_FOUND_MSG
                    sources = []
                else:
                    llm_messages = build_messages(prompt, hits, language=language)
                    with st.spinner("Thinking..."):
                        reply = ask_llm(llm_messages, provider=provider)
                    sources = hits

                st.markdown(reply)
                if sources:
                    with st.expander("Sources"):
                        for i, src in enumerate(sources, start=1):
                            preview = src["text"][:300].replace("\n", " ")
                            st.markdown(f"**[{i}] {src['source']} — Page {src['page']}**")
                            st.caption(preview)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": reply,
                    "sources": sources,
                })
                st.session_state.last_hits = sources
                st.session_state.pop("quiz", None)
            except Exception as exc:
                st.error(f"Error: {exc}")

# --- Quiz Me Section ---
if st.session_state.get("last_hits"):
    st.divider()
    if st.button("Quiz me"):
        try:
            with st.spinner("Generating quiz..."):
                st.session_state.quiz = generate_quiz(
                    st.session_state.last_hits, provider=provider
                )
        except Exception as exc:
            st.error(f"Could not generate quiz: {exc}")

if st.session_state.get("quiz"):
    with st.form("quiz_form"):
        st.subheader("Quick Quiz")
        user_answers = []
        for idx, q in enumerate(st.session_state.quiz, start=1):
            choice = st.radio(
                f"Q{idx}: {q['question']}",
                options=q["options"],
                key=f"quiz_q_{idx}",
            )
            user_answers.append(choice)
        submitted = st.form_submit_button("Submit quiz")

    if submitted:
        score = 0
        for idx, (q, ans) in enumerate(zip(st.session_state.quiz, user_answers), start=1):
            if ans == q["answer"]:
                score += 1
                st.success(f"Q{idx}: Correct! (Source: Page {q['page']})")
            else:
                st.error(f"Q{idx}: Incorrect. Correct answer: {q['answer']} (Source: Page {q['page']})")
        st.info(f"Score: {score} / {len(st.session_state.quiz)}")
