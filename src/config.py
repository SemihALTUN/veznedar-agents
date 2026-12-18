"""Central settings. Override any value with an environment variable."""
import os

# Read-only role scoped by Row Level Security (SQL agent and lookups).
AGENT_DATABASE_URL = os.getenv("AGENT_DATABASE_URL", "postgresql://agent_reader:reader@localhost:5434/bankdata")
# Role that can only EXECUTE the approved action functions (action agent).
ACTOR_DATABASE_URL = os.getenv("ACTOR_DATABASE_URL", "postgresql://agent_actor:actor@localhost:5434/bankdata")
# The contract agent calls the BankRAG API (github.com/SemihALTUN/bank-rag-assistant).
BANKRAG_URL = os.getenv("BANKRAG_URL", "http://127.0.0.1:8000")
OLLAMA_HOST = os.getenv("VEZNEDAR_OLLAMA_HOST", "http://127.0.0.1:11434")
CHAT_MODEL = os.getenv("CHAT_MODEL", "qwen3:8b")
# Keep the model in GPU memory between questions; reloading it costs 20-40 s.
KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE", "30m")
DEMO_CUSTOMER_ID = int(os.getenv("DEMO_CUSTOMER_ID", "1"))
