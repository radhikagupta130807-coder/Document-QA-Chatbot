import streamlit as st
from pypdf import PdfReader
from google import genai

# Page setup
st.set_page_config(page_title="Document Q&A Chatbot", page_icon="📄")
st.title("📄 Smart Document Q&A Chatbot")
st.write("Apni PDF ya TXT file upload karein aur usse jude koi bhi sawal poochein!")

# Sidebar mein API Key dalne ka option
with st.sidebar:
    st.header("🔑 Settings")
    api_key = st.text_input("Yahan apni Gemini API Key dalein:", type="password")
    st.markdown("[Free Gemini API Key yahan se lein](https://google.com)")

# Uploaded file (PDF ya TXT) se text nikalne ka function
def get_document_text(uploaded_file):
    text = ""
    if uploaded_file.name.endswith(".pdf"):
        pdf_reader = PdfReader(uploaded_file)
        for page in pdf_reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
    elif uploaded_file.name.endswith(".txt"):
        text = uploaded_file.read().decode("utf-8")
    return text

# File uploader (PDF aur TXT dono support karta hai)
uploaded_file = st.file_uploader("Apna document chunein (PDF ya TXT)", type=["pdf", "txt"])

if uploaded_file is not None:
    st.success(f"'{uploaded_file.name}' successfully upload ho gayi hai!")
    
    # Chat history save rakhne ke liye
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Purani chat screen par dikhayein
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # User ka sawal (Prompt)
    user_question = st.chat_input("Document ke baare mein apna sawal yahan likhein...")

    if user_question:
        if not api_key:
            st.error("⚠️ Kripya pehle left side (Sidebar) mein apni Gemini API Key dalein!")
        else:
            # User ka sawal dikhayein
            st.session_state.messages.append({"role": "user", "content": user_question})
            with st.chat_message("user"):
                st.markdown(user_question)

            # AI se jawab generate karein
            with st.chat_message("assistant"):
                with st.spinner("Document padhkar jawab taiyar kiya ja raha hai..."):
                    try:
                        doc_text = get_document_text(uploaded_file)
                        client = genai.Client(api_key=api_key)
                        
                        # Khaas Prompt taaki chatbot sirf uploaded file se hi jawab de
                        prompt = f"""
                        You are a helpful AI assistant. Read the document below carefully and answer the user's question accurately.
                        Strict Rule: Answer ONLY based on the text provided below. If the answer is not in the document, clearly say 'This information is not available in the uploaded document.'

                        Document Text:
                        {doc_text}

                        User Question: {user_question}
                        """
                        
                        response = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=prompt,
                        )
                        
                        answer = response.text
                        st.markdown(answer)
                        st.session_state.messages.append({"role": "assistant", "content": answer})
                        
                    except Exception as e:
                        st.error(f"Error aaya hai: {e}")