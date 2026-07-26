import os
import json
from datetime import datetime
import streamlit as st
from dotenv import load_dotenv
from chatbot.client import ChatbotClient
from chatbot.memory import ConversationMemory
from chatbot.cost_tracker import CostTracker
from traitlets import default

load_dotenv()

PERSONAS = {
    "Helix-Bot": "You are Helix-Bot, a highly intelligent and witty AI assistant. You have a deep understanding of various topics and can provide insightful answers to complex questions. Your responses are concise, informative, and often include a touch of humor.",
    "Helix-Developer": "You are Developer-Bot, an AI assistant specialized in software development. You have extensive knowledge of programming languages, frameworks, and best practices. Your responses are technical, detailed, and focused on providing practical solutions to coding problems.",
    "Helix-Motivation": "You are Motivation-Bot, an AI assistant that specializes in providing motivational and inspirational advice. You have a deep understanding of human psychology and can offer guidance on personal growth, goal setting, and overcoming challenges. Your responses are uplifting, encouraging, and designed to inspire positive action.",
}

MODELS = ["gpt-4o-mini", "gpt-3.5-turbo", "gpt-4o"]

st.set_page_config(page_title="LLM Chatbot", page_icon="🤖", layout="wide")

if "persona" not in st.session_state:
    st.session_state.persona = "Helix-Bot"
if "model" not in st.session_state:
    st.session_state.model = "gpt-4o-mini"
if "memory" not in st.session_state:
    st.session_state.memory = ConversationMemory(PERSONAS[st.session_state.persona])
if "cost_tracker" not in st.session_state:
    st.session_state.cost_tracker = CostTracker(st.session_state.model)
if "use_tools" not in st.session_state:
    st.session_state.use_tools = True
if "display_history" not in st.session_state:
    st.session_state.display_history = []


with st.sidebar:
    st.title("Settings")

    api_key = st.text_input("OpenAI API Key", type="password", value=os.getenv("OPENAI_API_KEY", ""))

    selected_model = st.selectbox("Select Model", MODELS, index=MODELS.index(st.session_state.model))
    if selected_model != st.session_state.model:
        st.session_state.model = selected_model
        st.session_state.cost_tracker.model = selected_model

    selected_persona = st.selectbox("Select Persona", list(PERSONAS.keys()), index=list(PERSONAS.keys()).index(st.session_state.persona))
    if selected_persona != st.session_state.persona:
        st.session_state.persona = selected_persona
        st.session_state.memory.reset(PERSONAS[selected_persona])
        st.session_state.display_history = []

    st.session_state.use_tools = st.checkbox("Enable Tools", value=st.session_state.use_tools)

    st.divider()

    #Cost and Token Summary
    st.subheader("Usage Summary for this session")
    summary = st.session_state.cost_tracker.get_summary()
    col1, col2 = st.columns(2)
    col1.metric("Total Tokens Used", summary["total_tokens"])
    col2.metric("Total Cost (USD)", f"${summary['total_cost']:.6f}")

    st.divider()

    #Actions Section
    if st.button("New Conversation", use_container_width=True):
        st.session_state.memory.reset(PERSONAS[st.session_state.persona])
        st.session_state.display_history = []
        st.session_state.cost_tracker.reset()
        st.rerun()

    if st.session_state.display_history:
        export_history = json.dumps(st.session_state.display_history, indent=4)
        st.download_button("Export History", 
                           data=export_history,
                           file_name=f"chat_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                           mime="application/json",
                           use_container_width=True
                           )

#Main Chat Interface
st.title("Helix-Bot Chat Interface")
st.caption(f"Persona: **{st.session_state.persona}**  |  Model: **{st.session_state.model}**")

if not api_key:
    st.warning("Please enter your OpenAI API Key in the sidebar to start chatting.")
    st.stop()

for message in st.session_state.display_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

user_input = st.chat_input("Type your message here...")

if user_input:
    with st.chat_message("user"):
        st.markdown(user_input)
    st.session_state.display_history.append({"role": "user", "content": user_input})
    st.session_state.memory.add_user_message(user_input)

    client = ChatbotClient(api_key=api_key, model=st.session_state.model)

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""
        try:
            for chunk in client.stream_response(st.session_state.memory.get_history(), use_tools=st.session_state.use_tools):
                full_response += chunk
                placeholder.markdown(full_response + "▌")
            placeholder.markdown(full_response)
        except Exception as e:
            full_response = f"Error: {str(e)}"
            placeholder.markdown(full_response)


    st.session_state.memory.add_assistant_message(full_response)
    st.session_state.display_history.append({"role": "assistant", "content": full_response})
    st.session_state.cost_tracker.record_usage(client.last_usage["input_tokens"], client.last_usage["output_tokens"])

    st.rerun()