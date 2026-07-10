import os
from langchain_groq import ChatGroq

# Create a new API token at https://console.groq.com/keys and set it as GROQ_API_KEY.
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# gemma2-9b-it: fast, cheap, good enough for structured extraction / summarization.
extraction_llm = ChatGroq(
    model="gemma2-9b-it",
    api_key=GROQ_API_KEY,
    temperature=0,  # deterministic — this model's output feeds structured DB fields
)

# llama-3.3-70b-versatile: stronger reasoning, used for the conversational agent
# itself (routing between tools, holding multi-turn context, phrasing replies).
chat_llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    api_key=GROQ_API_KEY,
    temperature=0.3,
)
