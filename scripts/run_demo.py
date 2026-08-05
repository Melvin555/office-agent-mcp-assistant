"""Run the office agent workflow from the command line."""

from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from office_agents.agents import OfficeWorkflowOrchestrator  # noqa: E402


def main() -> None:
    notes = (ROOT / "data" / "sample_meeting_notes.txt").read_text(encoding="utf-8")
    result = OfficeWorkflowOrchestrator().run(notes)

    print("\nSUMMARY")
    print(result.summary)

    print("\nACTION ITEMS")
    for item in result.action_items:
        print(f"- {item.owner}: {item.title} | {item.priority} | due {item.due_date}")
        print(f"  ticket: {item.ticket['ticket_id']} | workload: {item.workload_note}")

    print("\nEMAIL DRAFT")
    print(result.email_draft["body"])

    print("\nAGENT TRACE")
    for line in result.agent_log:
        print(f"- {line}")


if __name__ == "__main__":
    main()
