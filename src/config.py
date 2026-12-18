"""Central settings. Override any value with an environment variable."""
import os

# The agent connects with the read-only role; Row Level Security scopes it to one customer.
AGENT_DATABASE_URL = os.getenv("AGENT_DATABASE_URL", "postgresql://agent_reader:reader@localhost:5434/bankdata")
OLLAMA_HOST = os.getenv("VEZNEDAR_OLLAMA_HOST", "http://127.0.0.1:11434")
CHAT_MODEL = os.getenv("CHAT_MODEL", "qwen3:8b")
DEMO_CUSTOMER_ID = int(os.getenv("DEMO_CUSTOMER_ID", "1"))
