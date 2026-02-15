import re
from typing import Any

from .store import _load_config, load


def _tokenize(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-zA-Z0-9_]+", text.lower()) if len(t) > 1}


def _score_memory(memory: dict[str, Any], intent_tokens: set[str]) -> int:
    text = " ".join(
        str(memory.get(key, "")) for key in ["type", "content", "source"]
    ).lower()
    return sum(1 for token in intent_tokens if token in text)


def _pick_relevant_memories(memories: list[dict[str, Any]], intent: str, limit: int) -> list[dict[str, Any]]:
    if not memories:
        return []

    intent_tokens = _tokenize(intent)
    if not intent_tokens:
        return memories[-limit:]

    scored = []
    for idx, memory in enumerate(memories):
        score = _score_memory(memory, intent_tokens)
        scored.append((score, idx, memory))

    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    relevant = [item[2] for item in scored if item[0] > 0][:limit]

    if relevant:
        return relevant
    return memories[-limit:]


def build_context(intent: str) -> dict[str, Any]:
    config = _load_config()
    decision_limit = int(config.get("recent_decisions_limit", 5))
    memory_limit = int(config.get("relevant_memories_limit", 15))

    identity = load("identity")
    projects = load("projects")
    decisions = load("decisions")
    memories = load("memories")

    intent_lc = intent.lower()
    active_projects = [
        project
        for project in projects
        if intent_lc in str(project.get("domain", "")).lower()
        or intent_lc in str(project.get("id", "")).lower()
    ]

    return {
        "identity": identity,
        "active_projects": active_projects,
        "recent_decisions": decisions[-decision_limit:],
        "relevant_memories": _pick_relevant_memories(memories, intent, memory_limit),
    }
