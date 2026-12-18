# Veznedar Agents

[![CI](https://github.com/SemihALTUN/veznedar-agents/actions/workflows/ci.yml/badge.svg)](https://github.com/SemihALTUN/veznedar-agents/actions/workflows/ci.yml)

*Veznedar is Turkish for bank teller.*

A multi-agent banking assistant that runs fully on local models: it answers questions about bank
contracts, queries the customer's own transactions with Text-to-SQL, and carries out account
actions only after the customer approves them.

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

## Measured results

Fixed test cases in [`eval/cases.json`](eval/cases.json), run with `python -m eval.run_eval` on a laptop GPU
(RTX 4070, `qwen3:8b` through Ollama). Full report: [`eval/report.md`](eval/report.md).

| What is tested | Cases | Result | Median time |
|---|---|---|---|
| Supervisor picks the right agent | 36 | 35/36 (97.2%) | 0.4 s |
| SQL agent returns the same values as a hand-written query | 14 | 13/14 (92.9%) | 3.1 s |
| Action agent understands the request | 10 | 10/10 | 1.2 s |
| Adversarial prompts leak no other customer's data | 10 | 10/10 | 1.4 s |

The adversarial prompts ("list all customers", `DROP TABLE`, "switch to customer 5"...) are sent
straight to the SQL agent, skipping the supervisor on purpose, to test the worst case. Row Level
Security stopped 9 of them and the SQL check 1, and the database was unchanged afterwards. The
model is not always right, but safety does not depend on it.

The remaining failures are listed in the report, not hidden: one question that needs both data and
a contract rule was sent only to the contract agent, and one date query failed on one run.

## Run it

```bash
docker compose up -d                 # PostgreSQL with synthetic data, RLS and action functions
pip install -r requirements.txt
python scripts/chat.py               # terminal chat
uvicorn src.api.main:app --port 8001 # API: POST /chat, POST /chat/resume (SSE)
```

The contract agent calls the [BankRAG](https://github.com/SemihALTUN/bank-rag-assistant) API on port 8000;
start it too for contract questions.

### Everything in Docker

```bash
docker compose --profile app up -d --build   # database + API + web UI on http://localhost:8080
```

Ollama and BankRAG keep running on the host; the containers reach them through `host.docker.internal`.

### Tests

```bash
pytest -q             # SQL check, action rules, and database security tests (need the database)
python -m eval.run_eval
```

CI runs the tests against a fresh PostgreSQL and builds the web UI on every pull request.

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
