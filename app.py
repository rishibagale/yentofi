import streamlit as st
import os
from core.agent import YentofiAgent
from dotenv import load_dotenv

# Set page config
st.set_page_config(
    page_title="Yentofi — Adaptive Companion",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for premium mobile look
st.markdown("""
<style>
    .stChatMessage {
        border-radius: 15px;
        padding: 15px;
        margin-bottom: 10px;
    }
    .stChatInputContainer {
        padding-bottom: 20px;
    }
    [data-testid="stSidebar"] {
        background-color: #0e1117;
    }
    .main {
        background: radial-gradient(circle at center, #1e1e2e 0%, #0e1117 100%);
        color: white;
    }
    div.stButton > button:first-child {
        background-color: #6c5ce7;
        color: white;
        border-radius: 10px;
        border: none;
        padding: 10px 20px;
        transition: all 0.3s;
    }
    div.stButton > button:first-child:hover {
        background-color: #a29bfe;
        transform: scale(1.05);
    }
</style>
""", unsafe_allow_html=True)

def init_session():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "agent" not in st.session_state:
        st.session_state.agent = None
    if "first_message" not in st.session_state:
        st.session_state.first_message = True

def main():
    init_session()

    # Sidebar for configuration
    with st.sidebar:
        st.title("⚙️ Settings")
        
        # API Key space
        saved_key = os.environ.get("GROQ_API_KEY", "")
        api_key = st.text_input("Groq API Key", value=saved_key, type="password", help="Get your key at console.groq.com")
        save_key = st.checkbox("Save key to .env", value=False)
        
        if api_key:
            os.environ["GROQ_API_KEY"] = api_key
            if save_key:
                from dotenv import set_key
                set_key(".env", "GROQ_API_KEY", api_key)
                st.success("Key saved to .env")
            
        st.divider()
        st.markdown("### About Yentofi")
        st.info("Yentofi is an adaptive intelligence companion that grows with you. It builds a persistent model of your knowledge and challenges you.")
        
        if st.button("Clear Session"):
            if st.session_state.agent:
                st.session_state.agent.end_session()
            st.session_state.messages = []
            st.session_state.agent = None
            st.session_state.first_message = True
            st.rerun()

    # Main Chat UI
    st.title("🧠 Yentofi")
    st.caption("Adaptive Intelligence Companion")

    # Check for API Key
    if not os.environ.get("GROQ_API_KEY"):
        st.warning("Please enter your Groq API Key in the sidebar to start.")
        st.stop()

    # Re-initialize Agent if key changed or not present
    if st.session_state.agent is None or (hasattr(st.session_state, "current_key") and st.session_state.current_key != os.environ["GROQ_API_KEY"]):
        try:
            st.session_state.agent = YentofiAgent()
            st.session_state.current_key = os.environ["GROQ_API_KEY"]
        except Exception as e:
            st.error(f"Failed to initialize agent: {e}")
            st.stop()

    # Display chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Chat input
    if prompt := st.chat_input("What are we learning today?"):
        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        # Generate response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    if st.session_state.first_message:
                        response = st.session_state.agent.start_session(prompt)
                        st.session_state.first_message = False
                    else:
                        response = st.session_state.agent.chat(prompt)
                    st.markdown(response)
                    st.session_state.messages.append({"role": "assistant", "content": response})
                except Exception as e:
                    st.error(f"Error: {e}")

if __name__ == "__main__":
    main()
