# Office Agent MCP Assistant

![Office Agent MCP Assistant UI Preview](docs/images/ui-preview.svg)

A readable Python project that demonstrates how AI agents and an MCP-style tool
server can solve a common office problem:

> Turn messy meeting notes into clear action items, owner assignments, draft
> tickets, calendar suggestions, and a follow-up email.

The project is designed for learning and showcasing. The "AI agents" are small
Python classes with clear responsibilities. They use deterministic heuristics so
the demo runs locally without an API key. You can later replace those heuristics
with LLM calls while keeping the same agent flow.

## Recruiter-friendly summary

This project shows practical understanding of:

- agentic AI workflow design
- MCP-style tool use
- Python backend development
- simple JSON-RPC communication
- office automation use cases
- readable code organization
- UI-based product showcasing

## Product flow

![Agent and MCP Flow](docs/images/agent-mcp-flow.svg)

## Why this office problem?

In many offices, meetings create hidden work:

- decisions are buried inside notes
- owners and deadlines are unclear
- busy people get assigned more work without workload context
- follow-up emails and tickets are manually rewritten

This demo shows how agents can coordinate with office tools through an MCP-style
server to produce a clean action plan.

## What the app does

1. You paste meeting notes into the UI.
2. The orchestrator sends the notes through several agents.
3. Agents call the MCP-style server when they need office data or tool actions.
4. The UI shows:
   - meeting summary
   - extracted action items
   - owner profile and workload notes
   - draft ticket IDs
   - follow-up email draft
   - a trace of what each agent did

## Architecture

```text
office-agent-mcp-assistant/
├── app/
│   ├── main.py                  # optional FastAPI backend
│   └── static/                  # HTML, CSS, JS showcase UI
├── data/
│   ├── employees.json           # sample office directory
│   ├── workload.json            # sample workload data
│   ├── calendar_slots.json      # sample calendar availability
│   └── sample_meeting_notes.txt # sample showcase input
├── mcp_server/
│   └── office_mcp_server.py     # tiny MCP-style JSON-RPC tool server
├── office_agents/
│   ├── agents.py                # agent workflow
│   ├── mcp_client.py            # client used by agents to call tools
│   └── models.py                # shared dataclasses
├── scripts/
│   └── run_demo.py              # CLI demo
├── run_web.py                   # dependency-free Python web server
└── tests/
```

## Agent flow

```text
Meeting notes
    |
    v
IntakeAgent
    - reads the raw notes
    - creates a short business summary
    |
    v
ActionExtractorAgent
    - finds sentences that look like work commitments
    - extracts owner, due date, and priority
    |
    v
OwnerEnrichmentAgent
    - calls MCP tool: lookup_employee
    - calls MCP tool: get_team_workload
    - adds role, team, manager, skills, and workload warning
    |
    v
TicketDraftAgent
    - calls MCP tool: create_ticket_draft
    - creates one draft ticket per action item
    |
    v
FollowUpAgent
    - calls MCP tool: find_calendar_slots
    - calls MCP tool: save_email_draft
    - returns suggested meeting slot and email draft
    |
    v
UI result
```

## MCP concept in this project

MCP means the agent does not directly know how every office system works. It
asks a tool server to do specific things.

In this project, `mcp_server/office_mcp_server.py` is a tiny MCP-style server.
It accepts JSON-RPC-like messages over stdin and stdout.

Example request:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "lookup_employee",
  "params": {
    "name": "Ben Carter"
  }
}
```

Example response:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "name": "Ben Carter",
    "role": "Backend Engineer",
    "team": "Engineering"
  }
}
```

The available tools are:

- `tools/list`: lists available tools
- `lookup_employee`: returns employee details
- `get_team_workload`: returns current workload
- `find_calendar_slots`: finds available meeting slots
- `create_ticket_draft`: creates a draft ticket
- `save_email_draft`: saves a draft email

## How to run

The easiest showcase path uses only the Python standard library.

### 1. Run the web app

```bash
cd /Users/melvinharsono/workingdirectory/office-agent-mcp-assistant
python3 run_web.py
```

Open:

```text
http://127.0.0.1:8000
```

If your system uses `python` instead of `python3`, use `python run_web.py`.

### 2. Run the command-line demo

```bash
python3 scripts/run_demo.py
```

### 3. Optional: create a virtual environment

Create a virtual environment if you want to run the FastAPI backend or pytest
tests.

```bash
cd /Users/melvinharsono/workingdirectory/office-agent-mcp-assistant
python3 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
cd office-agent-mcp-assistant
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 4. Optional: install dependencies

```bash
pip install -r requirements.txt
```

### 5. Optional: run with FastAPI

```bash
uvicorn app.main:app --reload
```

Open:

```text
http://127.0.0.1:8000
```

### 6. Optional: run tests

```bash
pytest
```

## Showcase scenario

Use this story when presenting the product:

**Scenario:** A customer onboarding meeting just ended. The team has a messy
paragraph of notes. Nobody wants to manually rewrite the notes into Jira tickets,
check who owns what, inspect workload, find a follow-up slot, and draft an email.

### Demo script

1. Start the app with `python3 run_web.py`.
2. Open `http://127.0.0.1:8000`.
3. Click **Load sample**.
4. Explain that the input is intentionally messy meeting text.
5. Click **Run agents**.
6. Walk through the result:
   - The summary shows the main business issue.
   - The action cards show owners, priorities, due dates, and ticket IDs.
   - The workload note shows how the agent used office data before finalizing priority.
   - The email draft is ready for a manager to review.
   - The agent trace proves which agent did each step and where MCP tools were used.

### What to say during the MCP part

"The agents do not directly read every office system. They ask an MCP-style
server for tools. In a real company, this server could connect to Jira, Google
Calendar, Outlook, Slack, Notion, or an HR directory. The agent workflow stays
the same, but the tool server can be swapped for real integrations."

## Where to customize

- Add real employee data in `data/employees.json`.
- Add team workload data in `data/workload.json`.
- Add calendar windows in `data/calendar_slots.json`.
- Replace extraction heuristics in `office_agents/agents.py` with LLM calls.
- Replace `mcp_server/office_mcp_server.py` tool functions with real APIs.

## Learning notes

The code is intentionally simple:

- `OfficeWorkflowOrchestrator` coordinates agents.
- Each agent has one `run` method.
- Tool calls go through `OfficeMCPClient.call_tool(...)`.
- The UI calls only one backend endpoint: `POST /api/analyze`.

That makes the full flow easy to trace from browser click to final action plan.

## How to push this project to GitHub

These steps assume you want this project to become its own GitHub repository.

### 1. Go to the project folder

```bash
cd /Users/melvinharsono/workingdirectory/office-agent-mcp-assistant
```

### 2. Initialize Git

```bash
git init
git add .
git commit -m "Initial commit: office agent MCP assistant"
```

### 3. Create a GitHub repository

Option A: create it from the GitHub website.

1. Go to `https://github.com/new`.
2. Repository name suggestion: `office-agent-mcp-assistant`.
3. Keep it public if you want recruiters or interviewers to see it.
4. Do not add a README from GitHub, because this project already has one.
5. Click **Create repository**.

Option B: create it with GitHub CLI if you have `gh` installed.

```bash
gh repo create office-agent-mcp-assistant --public --source=. --remote=origin
```

### 4. Connect your local project to GitHub

If you used the GitHub website, GitHub will show a remote URL. It will look like
one of these:

```bash
git remote add origin https://github.com/YOUR_USERNAME/office-agent-mcp-assistant.git
```

or:

```bash
git remote add origin git@github.com:YOUR_USERNAME/office-agent-mcp-assistant.git
```

Use your real GitHub username.

### 5. Push the code

```bash
git branch -M main
git push -u origin main
```

### 6. Check the GitHub page

After pushing, open:

```text
https://github.com/YOUR_USERNAME/office-agent-mcp-assistant
```

Confirm that:

- the README renders correctly
- the two images appear near the top
- the project structure is visible
- the run instructions are easy to follow

## Suggested GitHub description

```text
Python demo of agentic AI and MCP-style office automation: turns meeting notes into action items, draft tickets, calendar suggestions, and follow-up emails.
```

## Suggested GitHub topics

```text
python, ai-agents, mcp, office-automation, fastapi, json-rpc, agentic-ai
```
