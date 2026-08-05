from pathlib import Path

from office_agents.agents import OfficeWorkflowOrchestrator
from office_agents.agents import ActionExtractorAgent


ROOT = Path(__file__).resolve().parents[1]


def test_workflow_extracts_actions_and_uses_mcp_tools():
    notes = (ROOT / "data" / "sample_meeting_notes.txt").read_text(encoding="utf-8")
    result = OfficeWorkflowOrchestrator().run(notes)

    assert result.summary
    assert len(result.action_items) >= 4
    assert any(item.owner == "Ben Carter" for item in result.action_items)
    assert all(item.ticket["status"] == "draft" for item in result.action_items)
    assert result.email_draft["status"] == "saved_draft"
    assert any("MCP server connected" in line for line in result.agent_log)


def test_extractor_uses_committing_owner_when_sentence_mentions_another_person():
    notes = "Mia will review the engineering risk list once Ben has the API details."

    items = ActionExtractorAgent().run(notes)

    assert items[0].owner == "Mia Rodriguez"
