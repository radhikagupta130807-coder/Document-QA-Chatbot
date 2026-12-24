import streamlit as st
from pypdf import PdfReader
from google import genai
from datetime import datetime

# Page Configuration
st.set_page_config(
    page_title="DocuMind AI | Enterprise Document Q&A",
    page_icon="📄",
    layout="wide"
)

st.title("📄 DocuMind AI: Intelligent Document Q&A Assistant")
st.markdown("Upload a **PDF** or **TXT** document to generate executive summaries and ask context-grounded questions.")

# Sidebar Settings & Document Metrics
with st.sidebar:
    st.header("🔑 API Configuration")
    api_key = st.text_input("Enter Google Gemini API Key:", type="password")
    st.markdown("[Get a Free Gemini API Key (Google AI Studio)](https://google.com)")
    st.divider()

# Extract Text & Metadata from Uploaded Document
@st.cache_data(show_spinner=False)
def extract_document_data(file_bytes, file_name):
    import io
    text = ""
    page_count = 1
    if file_name.endswith(".pdf"):
        pdf_reader = PdfReader(io.BytesIO(file_bytes))
        page_count = len(pdf_reader.pages)
        for idx, page in enumerate(pdf_reader.pages):
            extracted = page.extract_text()
            if extracted:
                text += f"\n--- Page {idx + 1} ---\n{extracted}"
    elif file_name.endswith(".txt"):
        text = file_bytes.decode("utf-8")
    word_count = len(text.split())
    return text, page_count, word_count

# File Uploader
uploaded_file = st.file_uploader("Upload Document (PDF or TXT)", type=["pdf", "txt"])

if uploaded_file is not None:
    file_bytes = uploaded_file.getvalue()
    doc_text, page_count, word_count = extract_document_data(file_bytes, uploaded_file.name)

    # Reset chat if a new file is uploaded
    if "current_file" not in st.session_state or st.session_state.current_file != uploaded_file.name:
        st.session_state.current_file = uploaded_file.name
        st.session_state.messages = []

    # Sidebar Document Stats & Actions
    with st.sidebar:
        st.subheader("📊 Document Analytics")
        col_a, col_b = st.columns(2)
        col_a.metric("Pages", page_count)
        col_b.metric("Words", f"{word_count:,}")

        st.divider()
        st.subheader("⚡ Quick Actions")
        summarize_btn = st.button("📝 Generate Executive Summary", use_container_width=True)
        if st.button("🗑️ Clear Chat History", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

        if st.session_state.messages:
            transcript = f"DocuMind AI Transcript - {uploaded_file.name}\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n" + "="*50 + "\n\n"
            for msg in st.session_state.messages:
                role_label = "USER" if msg["role"] == "user" else "ASSISTANT"
                transcript += f"[{role_label}]:\n{msg['content']}\n\n"
            st.download_button(
                "⬇️ Download Chat Transcript",
                data=transcript.encode("utf-8"),
                file_name=f"transcript_{uploaded_file.name}.txt",
                mime="text/plain",
                use_container_width=True
            )

    st.success(f"✅ Loaded **{uploaded_file.name}** ({page_count} pages, {word_count:,} words)")

    # Helper to call Gemini with strict grounding
    def ask_gemini(query, is_summary=False):
        client = genai.Client(api_key=api_key)
        recent_history = "\n".join(
            [f"{m['role'].capitalize()}: {m['content']}" for m in st.session_state.messages[-4:]]
        )
        if is_summary:
            task_instruction = "Provide a concise, well-structured Executive Summary of this document with 5-7 key bullet points and main takeaways."
        else:
            task_instruction = f"Answer the user's question accurately.\nRecent Conversation:\n{recent_history}\n\nUser Question: {query}"

        prompt = f"""
        You are an enterprise AI Document Analyst.
        STRICT GROUNDING RULE: Answer ONLY using facts explicitly stated in the Document Text below. 
        If the answer cannot be found in the document, reply exactly: "This information is not available in the uploaded document."
        Cite page numbers (e.g., [Page 1]) when available.

        Document Text:
        {doc_text}

        Task:
        {task_instruction}
        """
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        return response.text

    # Handle 1-Click Summary
    if summarize_btn:
        if not api_key:
            st.error("⚠️ Please enter your Google Gemini API Key in the sidebar first!")
        else:
            st.session_state.messages.append({"role": "user", "content": "Generate an Executive Summary of this document."})
            with st.spinner("Analyzing document and generating summary..."):
                try:
                    summary = ask_gemini("", is_summary=True)
                    st.session_state.messages.append({"role": "assistant", "content": summary})
                except Exception as e:
                    st.error(f"API Error: {e}")

    # Display Chat History
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Chat Input
    user_question = st.chat_input("Ask a question about the uploaded document...")

    if user_question:
        if not api_key:
            st.error("⚠️ Please enter your Google Gemini API Key in the sidebar first!")
        else:
            st.session_state.messages.append({"role": "user", "content": user_question})
            with st.chat_message("user"):
                st.markdown(user_question)

            with st.chat_message("assistant"):
                with st.spinner("Searching document for grounded answer..."):
                    try:
                        answer = ask_gemini(user_question, is_summary=False)
                        st.markdown(answer)
                        st.session_state.messages.append({"role": "assistant", "content": answer})
                        st.rerun()
                    except Exception as e:
                        st.error(f"API Error: {e}")