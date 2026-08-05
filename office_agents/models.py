"""Shared data shapes for the office agent workflow."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ActionItem:
    title: str
    owner: str
    due_date: str
    priority: str
    source_sentence: str
    owner_profile: dict = field(default_factory=dict)
    workload_note: str = ""
    ticket: dict = field(default_factory=dict)


@dataclass
class WorkflowResult:
    summary: str
    action_items: list[ActionItem]
    follow_up_slots: list[dict]
    email_draft: dict
    agent_log: list[str]
