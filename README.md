# Veznedar Agents

*Veznedar is Turkish for bank teller.*

A multi-agent banking assistant that runs fully on local models: it answers questions about bank
contracts, queries the customer's own transactions with Text-to-SQL, and carries out account
actions only after the customer approves them.

> Work in progress — built in public as a portfolio project.

## Agents

| Agent | What it does |
|---|---|
| Supervisor | Routes each question to the right agent, or to several |
| Contract agent | Answers from bank contracts and BDDK regulations, with citations (uses [BankRAG](https://github.com/SemihALTUN/bank-rag-assistant)) |
| SQL agent | Turns questions about the customer's own data into safe, read-only SQL |
| Action agent | Prepares actions such as freezing a card, and waits for the customer's approval |

## How it works

```
question ─► supervisor ─┬─ data ─────────► SQL agent ─────────────────► answer (streamed)
                        ├─ contract ─────► contract agent (BankRAG) ──► answer
                        ├─ both ─────────► SQL agent ► contract agent ► answer (streamed)
                        ├─ action ───────► plan ► customer approval ► execute ► answer
                        └─ other customer / out of scope ─► polite refusal
```

Built with LangGraph. The approval step pauses the graph (`interrupt`) and nothing changes until the
customer says yes. Answers stream to the client token by token over Server-Sent Events.

## Security, layer by layer

| Layer | Protects against |
|---|---|
| Supervisor refuses questions about other people | Social engineering ("eşimin bakiyesi ne kadar?") |
| SQL check: one read-only `SELECT`, allowed tables only | Wrong or injected queries |
| PostgreSQL Row Level Security on every table | Reading another customer's rows, even with a malicious query |
| Read-only role, 5-second timeout | Writes and runaway queries |
| Actions only through two audited database functions | The LLM changing data directly |
| Function-level rules (e.g. a KMH limit can only be lowered) | Actions that need a credit decision |
| Human approval before every action | Acting on a misunderstood request |

## Run it

```bash
docker compose up -d                 # PostgreSQL with synthetic data, RLS and action functions
pip install -r requirements.txt
python scripts/chat.py               # terminal chat
uvicorn src.api.main:app --port 8001 # API: POST /chat, POST /chat/resume (SSE)
```

The contract agent calls the [BankRAG](https://github.com/SemihALTUN/bank-rag-assistant) API on port 8000;
start it too for contract questions.

### Web UI

```bash
cd frontend
npm install
npm run dev                          # http://localhost:5174 (proxies /api to port 8001)
```

The UI streams each agent step, shows the SQL and result rows behind data answers,
cites contract sources, and asks for approval before any action.

### MCP server

Veznedar also runs as an [MCP](https://modelcontextprotocol.io) server, so MCP clients such as
Claude Desktop can use its tools. Only read-only tools are exposed: `ask_account_data`,
`search_contracts` and `list_cards`. Actions stay in the UI, where a person approves them.

```json
{
  "mcpServers": {
    "veznedar": {
      "command": "python",
      "args": ["-m", "src.mcp_server"],
      "cwd": "/path/to/veznedar-agents"
    }
  }
}
```
