# LLM Chatbot (OpenAI API + Streamlit)

A multi-turn conversational chatbot built directly on the OpenAI API — no
frameworks like LangChain, no RAG — to demonstrate core LLM application
engineering skills: streaming, function calling, retry/error handling,
and cost tracking.

## Features

| Feature | Why it matters |
|---|---|
| **Multi-turn memory** | Maintains full conversation context across turns |
| **Streaming responses** | Token-by-token output for a responsive UX |
| **Persona switching** | Swap system prompts (General / Coding Tutor / Career Coach) to demonstrate prompt engineering |
| **Function calling** | Model can invoke a `calculator` and `word_counter` tool when needed |
| **Retry logic** | Exponential backoff on rate limits / connection errors |
| **Token & cost tracking** | Live token counts and estimated USD cost per session |
| **Chat export** | Download the conversation as JSON |
| **Model switching** | Compare `gpt-4o-mini`, `gpt-3.5-turbo`, `gpt-4o` |

## Architecture

```
llm-chatbot/
├── app.py                 # Streamlit UI - state management & rendering only
├── chatbot/
│   ├── client.py           # OpenAI API wrapper: streaming + retries + tool-call loop
│   ├── memory.py           # Conversation history management
│   ├── tools.py             # Function-calling tool schemas + implementations
│   └── cost_tracker.py      # Token counting (tiktoken) + cost estimation
├── outputs/                 # Exported chat transcripts
├── requirements.txt
└── .env
```

The UI layer (`app.py`) is deliberately kept "dumb" — all core logic lives
in `chatbot/`, so the engine could be reused behind a FastAPI backend or
CLI without changes.

## Setup

```bash
git clone https://github.com/VjUdbhav/LLM-Chatbot.git
cd llm-chatbot
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env .env
# then edit .env and paste your OpenAI API key
```

## Run

```bash
streamlit run app.py
```

The app opens at `http://localhost:8501`. Enter your API key in the
sidebar (or rely on `.env`), pick a persona and model, and start chatting.

## How function calling works here

1. The user asks something like *"what's 847 * 23?"*
2. The model decides it needs the `calculator` tool and returns a
   structured tool-call request instead of text.
3. `client.py` detects this, runs `calculator("847 * 23")` locally, and
   sends the result back to the model as a `tool` role message.
4. The model uses that exact result to write its final natural-language
   answer — no risk of arithmetic hallucination.

## Known limitations (documented deliberately, not accidentally)

- No RAG / external knowledge retrieval — answers rely only on the
  model's built-in knowledge plus the two demo tools.
- No persistent storage across sessions — history resets on page reload
  (a natural "future work" extension: swap `ConversationMemory` for a
  SQLite-backed store).
- Cost estimates use hardcoded per-model pricing that must be updated
  manually if OpenAI changes prices.
- Tool-call messages aren't persisted into long-term memory — only the
  final assistant answer is, to keep context lean.

## Possible extensions

- Persist chats to SQLite for history across sessions
- Add authentication for multi-user deployment
- Add more tools (web search, unit conversion)
- Deploy to Streamlit Community Cloud
