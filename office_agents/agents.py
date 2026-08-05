"""Readable AI-agent workflow for turning meeting notes into office follow-up.

The agents use lightweight heuristics so the project works without paid API
keys. In a real deployment, each `run` method could call an LLM while keeping
the same responsibilities and MCP tool calls.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Iterable

from office_agents.mcp_client import OfficeMCPClient
from office_agents.models import ActionItem, WorkflowResult


KNOWN_NAMES = [
    "Ava Chen",
    "Ben Carter",
    "Mia Rodriguez",
    "Noah Patel",
    "Sophia Kim",
    "Liam Brooks",
]

FIRST_NAME_TO_FULL = {name.split()[0].lower(): name for name in KNOWN_NAMES}


class IntakeAgent:
    """Reads messy notes and extracts a short business summary."""

    def run(self, notes: str) -> str:
        sentences = _split_sentences(notes)
        meaningful = [sentence for sentence in sentences if len(sentence.split()) >= 8]
        if not meaningful:
            return "No clear meeting details were found."
        return " ".join(meaningful[:2])


class ActionExtractorAgent:
    """Finds action items, owners, priorities, and due dates."""

    ACTION_WORDS = ("should", "will", "needs to", "must", "follow up", "prepare")

    def run(self, notes: str) -> list[ActionItem]:
        items: list[ActionItem] = []
        for sentence in _split_sentences(notes):
            lowered = sentence.lower()
            owner = _find_owner(sentence)
            if not owner or not any(word in lowered for word in self.ACTION_WORDS):
                continue

            title = _make_title(sentence, owner)
            items.append(
                ActionItem(
                    title=title,
                    owner=owner,
                    due_date=_find_due_date(sentence),
                    priority=_find_priority(sentence),
                    source_sentence=sentence,
                )
            )
        return items


class OwnerEnrichmentAgent:
    """Uses MCP office tools to enrich owners and check workload."""

    def run(self, items: list[ActionItem], mcp: OfficeMCPClient) -> list[ActionItem]:
        workload = mcp.call_tool("get_team_workload")["workload"]
        workload_by_name = {entry["name"]: entry for entry in workload}

        for item in items:
            item.owner_profile = mcp.call_tool("lookup_employee", name=item.owner)
            owner_load = workload_by_name.get(item.owner)
            item.workload_note = owner_load["capacity_note"] if owner_load else "No workload data found."
            if owner_load and owner_load["open_tasks"] >= 7 and item.priority != "High":
                item.priority = "Medium"
                item.workload_note += " Priority raised because the owner is already busy."
        return items


class TicketDraftAgent:
    """Turns each action item into a draft ticket through the MCP server."""

    def run(self, items: list[ActionItem], mcp: OfficeMCPClient) -> list[ActionItem]:
        for item in items:
            item.ticket = mcp.call_tool(
                "create_ticket_draft",
                title=item.title,
                owner=item.owner,
                priority=item.priority,
                due_date=item.due_date,
                details=item.source_sentence,
            )
        return items


class FollowUpAgent:
    """Finds follow-up meeting slots and drafts a concise email."""

    def run(self, summary: str, items: list[ActionItem], mcp: OfficeMCPClient) -> tuple[list[dict], dict]:
        owners = _unique(item.owner for item in items)
        slots = mcp.call_tool("find_calendar_slots", attendees=owners[:4])["slots"]
        if not slots:
            slots = mcp.call_tool("find_calendar_slots")["slots"][:2]

        body_lines = [
            "Hi team,",
            "",
            "Here is the proposed follow-up from the meeting:",
            f"Summary: {summary}",
            "",
            "Action items:",
        ]
        for item in items:
            body_lines.append(f"- {item.owner}: {item.title} ({item.priority}, due {item.due_date})")

        if slots:
            body_lines.extend(["", f"Suggested follow-up slot: {slots[0]['slot']}"])

        body_lines.extend(["", "Thanks,"])

        email = mcp.call_tool(
            "save_email_draft",
            to=owners,
            subject="Meeting follow-up and action plan",
            body="\n".join(body_lines),
        )
        return slots, email


class OfficeWorkflowOrchestrator:
    """Coordinates the agents and records a simple audit trail."""

    def __init__(self) -> None:
        self.intake_agent = IntakeAgent()
        self.extractor_agent = ActionExtractorAgent()
        self.owner_agent = OwnerEnrichmentAgent()
        self.ticket_agent = TicketDraftAgent()
        self.follow_up_agent = FollowUpAgent()

    def run(self, notes: str) -> WorkflowResult:
        log: list[str] = []
        with OfficeMCPClient() as mcp:
            tool_names = [tool["name"] for tool in mcp.call_tool("tools/list")["tools"]]
            log.append(f"MCP server connected. Available tools: {', '.join(tool_names)}")

            summary = self.intake_agent.run(notes)
            log.append("IntakeAgent summarized the meeting context.")

            items = self.extractor_agent.run(notes)
            log.append(f"ActionExtractorAgent found {len(items)} action item(s).")

            items = self.owner_agent.run(items, mcp)
            log.append("OwnerEnrichmentAgent looked up owners and workload through MCP tools.")

            items = self.ticket_agent.run(items, mcp)
            log.append("TicketDraftAgent created draft tickets through the MCP server.")

            slots, email = self.follow_up_agent.run(summary, items, mcp)
            log.append("FollowUpAgent found meeting slots and saved an email draft through MCP tools.")

        return WorkflowResult(
            summary=summary,
            action_items=items,
            follow_up_slots=slots,
            email_draft=email,
            agent_log=log,
        )


def _split_sentences(text: str) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text.strip())
    if not cleaned:
        return []
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", cleaned) if part.strip()]


def _find_owner(sentence: str) -> str | None:
    lowered = sentence.lower()
    matches: list[tuple[int, str]] = []
    for first, full in FIRST_NAME_TO_FULL.items():
        found = re.search(rf"\b{re.escape(first)}\b", lowered)
        if found:
            matches.append((found.start(), full))
    if not matches:
        return None
    matches.sort(key=lambda match: match[0])
    return matches[0][1]


def _find_due_date(sentence: str) -> str:
    lowered = sentence.lower()
    due_patterns = [
        (r"\bby ([a-z]+day)\b", "by {match}"),
        (r"\b(tomorrow)\b", "{match}"),
        (r"\b(next week)\b", "{match}"),
        (r"\bby (friday|monday|tuesday|wednesday|thursday)\b", "by {match}"),
    ]
    for pattern, template in due_patterns:
        found = re.search(pattern, lowered)
        if found:
            return template.format(match=found.group(1).title())
    return "No explicit due date"


def _find_priority(sentence: str) -> str:
    lowered = sentence.lower()
    high_markers = ("blocked", "customer", "fails", "risk", "steering committee")
    medium_markers = ("review", "prepare", "refresh", "status update")
    if any(marker in lowered for marker in high_markers):
        return "High"
    if any(marker in lowered for marker in medium_markers):
        return "Medium"
    return "Normal"


def _make_title(sentence: str, owner: str) -> str:
    title = re.sub(rf"\b{re.escape(owner.split()[0])}\b", "", sentence, flags=re.IGNORECASE)
    title = re.sub(r"\b(should|will|needs to|must)\b", "", title, flags=re.IGNORECASE)
    title = re.sub(r"\s+", " ", title).strip(" .")
    words = title.split()
    if len(words) > 13:
        title = " ".join(words[:13]) + "..."
    return title[:1].upper() + title[1:]


def _unique(values: Iterable[str]) -> list[str]:
    counts = Counter(values)
    return list(counts.keys())
