"""Streamlit Web UI for Yentofi — mobile-friendly adaptive companion."""

from __future__ import annotations

import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv, set_key

from core.agent import ConfigurationError, YentofiAgent, YentofiError
from core.config import (
    DEFAULT_MODEL,
    DEFAULT_PROFILE_PATH,
    RECOMMENDED_MODELS,
    AgentConfig,
    is_valid_api_key,
)

load_dotenv()

st.set_page_config(
    page_title="Yentofi — Adaptive Companion",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Theme-safe styling that works cleanly across light and dark modes.
st.markdown(
    """
<style>
    .stChatMessage {
        border-radius: 14px;
        padding: 12px 16px;
        margin-bottom: 10px;
    }
    .stChatInputContainer {
        padding-bottom: 16px;
    }
    div.stButton > button {
        border-radius: 10px;
        transition: transform 0.15s ease;
    }
    div.stButton > button:hover {
        transform: translateY(-1px);
    }
</style>
""",
    unsafe_allow_html=True,
)


def init_session() -> None:
    """Initialize Streamlit session state keys."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "agent" not in st.session_state:
        st.session_state.agent = None
    if "current_key" not in st.session_state:
        st.session_state.current_key = ""
    if "current_model" not in st.session_state:
        st.session_state.current_model = os.environ.get("YENTOFI_MODEL", DEFAULT_MODEL)
    if "session_feedback" not in st.session_state:
        st.session_state.session_feedback = None


def _render_profile_sidebar(agent: YentofiAgent) -> None:
    """Display a read-only summary of the user's local adaptive profile."""
    summary = agent.profile.summary()
    with st.expander("Your Adaptive Profile", expanded=False):
        st.caption(f"Sessions completed: **{summary.get('session_count', 0)}**")
        domains = summary.get("knowledge_domains") or {}
        if domains:
            st.markdown("**Knowledge Domains**")
            for domain, level in domains.items():
                st.write(f"- {domain}: `{level}`")
        for label, key in (
            ("Interests", "interests"),
            ("Goals", "current_goals"),
            ("Knowledge Gaps", "knowledge_gaps"),
            ("Thinking Patterns", "thinking_patterns"),
        ):
            items = summary.get(key) or []
            if items:
                st.markdown(f"**{label}**")
                st.write(", ".join(items))
        if not any(
            [
                domains,
                summary.get("interests"),
                summary.get("current_goals"),
                summary.get("knowledge_gaps"),
                summary.get("thinking_patterns"),
            ]
        ):
            st.caption(
                "No profile insights yet. Complete a session and save it to build your model."
            )


def _save_api_key_to_env(api_key: str) -> None:
    """Persist a validated Groq API key to the local .env file."""
    env_path = Path(".env")
    if not env_path.exists():
        env_path.write_text("", encoding="utf-8")
    set_key(str(env_path), "GROQ_API_KEY", api_key)


def main() -> None:
    init_session()

    with st.sidebar:
        st.title("⚙️ Settings")

        if st.session_state.session_feedback:
            level, text = st.session_state.session_feedback
            getattr(st, level)(text)
            st.session_state.session_feedback = None

        raw_env_key = os.environ.get("GROQ_API_KEY", "")
        prefill_key = raw_env_key if is_valid_api_key(raw_env_key) else ""
        api_key = st.text_input(
            "Groq API Key",
            value=prefill_key,
            type="password",
            help="Get a free key at console.groq.com",
        ).strip()

        if is_valid_api_key(api_key):
            os.environ["GROQ_API_KEY"] = api_key
            if st.button("Save key to .env", use_container_width=True):
                _save_api_key_to_env(api_key)
                st.success("API key saved to .env")
        elif api_key:
            st.warning("Please enter a real Groq API key (not the example placeholder).")

        env_model = os.environ.get("YENTOFI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
        model_options = list(RECOMMENDED_MODELS) + ["Custom..."]
        default_index = (
            model_options.index(env_model)
            if env_model in RECOMMENDED_MODELS
            else len(model_options) - 1
        )
        selected_option = st.selectbox("Groq Model", options=model_options, index=default_index)
        if selected_option == "Custom...":
            custom_model = st.text_input("Custom Model ID", value=env_model).strip()
            selected_model = custom_model or DEFAULT_MODEL
        else:
            selected_model = selected_option
        os.environ["YENTOFI_MODEL"] = selected_model

        st.divider()
        st.markdown("### About Yentofi")
        st.info(
            "Yentofi is an adaptive intelligence companion that grows with you. "
            "It builds a persistent local profile of your knowledge and challenges you."
        )

        agent = st.session_state.agent
        if agent is not None:
            if agent.session_goal:
                st.markdown("### Current Session Goal")
                st.caption(agent.session_goal)
            _render_profile_sidebar(agent)

            col1, col2 = st.columns(2)
            with col1:
                if st.button("End & Save", use_container_width=True):
                    result = agent.end_session()
                    if result.get("updated"):
                        st.session_state.session_feedback = (
                            "success",
                            "Session saved and profile updated.",
                        )
                    elif result.get("reason") == "insufficient_history":
                        st.session_state.session_feedback = (
                            "info",
                            "Session cleared (no conversation turns to save).",
                        )
                    else:
                        reason = result.get("reason")
                        st.session_state.session_feedback = (
                            "warning",
                            f"Session cleared, but profile update skipped ({reason}).",
                        )
                    st.session_state.messages = []
                    st.session_state.agent = None
                    st.rerun()
            with col2:
                if st.button("Reset Chat", use_container_width=True):
                    st.session_state.messages = []
                    agent.session.reset()
                    st.session_state.session_feedback = ("info", "Started a fresh session.")
                    st.rerun()

    st.title("🧠 Yentofi")
    st.caption("Adaptive Intelligence Companion")

    active_key = os.environ.get("GROQ_API_KEY", "")
    if not is_valid_api_key(active_key):
        st.warning("Enter a valid Groq API Key in the sidebar to start.")
        st.stop()

    key_changed = st.session_state.agent is not None and st.session_state.current_key != active_key
    if key_changed and st.session_state.agent.session.has_conversation:
        st.session_state.agent.end_session()
        st.session_state.messages = []

    if st.session_state.agent is None or key_changed:
        try:
            config = AgentConfig.from_env(
                api_key=active_key,
                model=selected_model,
                profile_path=os.environ.get("YENTOFI_PROFILE_PATH", DEFAULT_PROFILE_PATH),
            )
            st.session_state.agent = YentofiAgent(config=config)
            st.session_state.current_key = active_key
            st.session_state.current_model = selected_model
        except (ValueError, ConfigurationError) as exc:
            st.error(f"Failed to initialize agent: {exc}")
            st.stop()
    elif st.session_state.current_model != selected_model:
        st.session_state.agent.model = selected_model
        st.session_state.current_model = selected_model

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("What are we learning today?"):
        cleaned_prompt = prompt.strip()
        if not cleaned_prompt:
            st.stop()

        with st.chat_message("user"):
            st.markdown(cleaned_prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    agent = st.session_state.agent
                    if not agent.history and not agent.session_goal:
                        response = agent.start_session(cleaned_prompt)
                    else:
                        response = agent.chat(cleaned_prompt)
                    st.markdown(response)
                    st.session_state.messages.append({"role": "user", "content": cleaned_prompt})
                    st.session_state.messages.append({"role": "assistant", "content": response})
                except YentofiError as exc:
                    st.error(f"Could not generate response: {exc}")
                except Exception as exc:
                    st.error(f"Unexpected error: {exc}")


if __name__ == "__main__":
    main()
