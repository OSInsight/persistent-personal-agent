import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .store import _load_config, load, save

MEMORY_PREFIXES = {
    "principle": "principle:",
    "preference": "preference:",
    "goal": "goal:",
    "working_style": "working_style:",
}

DECISION_PREFIXES = ("decision:", "decide:", "choice:", "chosen:")


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _clean_line(line: str) -> str:
    return re.sub(r"^[-*\d.\s]+", "", line).strip()


def _extract_projects(text: str) -> list[str]:
    projects = set(re.findall(r"(?:project[:\s#\-]+)([a-zA-Z0-9_\-]+)", text, flags=re.IGNORECASE))
    return sorted(projects)


def _extract_decisions(lines: list[str], source: str) -> list[dict[str, Any]]:
    decisions = []
    for raw_line in lines:
        line = _clean_line(raw_line)
        lower = line.lower()

        prefix = next((p for p in DECISION_PREFIXES if lower.startswith(p)), None)
        if not prefix:
            continue

        choice = line.split(":", 1)[1].strip() if ":" in line else line
        if not choice:
            continue

        decisions.append(
            {
                "context": f"Extracted from {source}",
                "choice": choice,
                "reasoning": "",
                "timestamp": _now_iso(),
                "projects": _extract_projects(line),
            }
        )

    return decisions


def _extract_memories(lines: list[str], source: str) -> list[dict[str, Any]]:
    memories = []

    for raw_line in lines:
        line = _clean_line(raw_line)
        lower = line.lower()

        matched_type = None
        for memory_type, prefix in MEMORY_PREFIXES.items():
            if lower.startswith(prefix):
                matched_type = memory_type
                break

        if not matched_type:
            continue

        content = line.split(":", 1)[1].strip() if ":" in line else line
        if not content:
            continue

        memories.append(
            {
                "type": matched_type,
                "content": content,
                "confidence": 0.7,
                "source": source,
                "created_at": _now_iso(),
            }
        )

    return memories


def summarize_session(session_text: str) -> dict[str, Any]:
    lines = [_clean_line(line) for line in session_text.splitlines() if line.strip()]
    summary = " ".join(lines[:3])[:500]

    topic_counter: dict[str, int] = {}
    for token in re.findall(r"[a-zA-Z][a-zA-Z0-9_\-]{2,}", session_text.lower()):
        if token in {"the", "and", "for", "that", "with", "this", "from", "have", "will", "into"}:
            continue
        topic_counter[token] = topic_counter.get(token, 0) + 1

    key_topics = [
        topic for topic, _ in sorted(topic_counter.items(), key=lambda item: item[1], reverse=True)[:8]
    ]

    decisions_detected = [
        decision["choice"]
        for decision in _extract_decisions(lines, source="session")
    ]

    return {
        "summary": summary,
        "key_topics": key_topics,
        "decisions_detected": decisions_detected,
    }


def extract_memory_delta(session_text: str, source: str) -> dict[str, Any]:
    lines = [line for line in session_text.splitlines() if line.strip()]
    memories_to_add = _extract_memories(lines, source)
    decisions_to_add = _extract_decisions(lines, source)

    return {
        "memories_to_add": memories_to_add,
        "decisions_to_add": decisions_to_add,
    }


def append_memories(new_items: list[dict[str, Any]]) -> int:
    if not new_items:
        return 0

    memories = load("memories")
    seen = {
        (
            str(item.get("type", "")).strip().lower(),
            str(item.get("content", "")).strip().lower(),
        )
        for item in memories
    }

    added = 0
    for item in new_items:
        key = (
            str(item.get("type", "")).strip().lower(),
            str(item.get("content", "")).strip().lower(),
        )
        if key in seen:
            continue
        memories.append(item)
        seen.add(key)
        added += 1

    if added:
        save("memories", memories)
    return added


def append_decisions(new_items: list[dict[str, Any]]) -> int:
    if not new_items:
        return 0

    decisions = load("decisions")
    seen = {
        (
            str(item.get("context", "")).strip().lower(),
            str(item.get("choice", "")).strip().lower(),
        )
        for item in decisions
    }

    added = 0
    for item in new_items:
        key = (
            str(item.get("context", "")).strip().lower(),
            str(item.get("choice", "")).strip().lower(),
        )
        if key in seen:
            continue
        decisions.append(item)
        seen.add(key)
        added += 1

    if added:
        save("decisions", decisions)
    return added


def _archive_session(session_name: str, payload: dict[str, Any]) -> Path:
    config = _load_config()
    archive_dir = config.get("session_archive_dir", "data/sessions")

    path = Path(archive_dir)
    if not path.is_absolute():
        path = Path(__file__).resolve().parents[2] / path
    path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    file_name = f"{Path(session_name).stem}_{timestamp}.json"
    archive_path = path / file_name
    archive_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return archive_path


def process_session_file(file_path: str) -> dict[str, Any]:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Session file not found: {file_path}")

    content = path.read_text(encoding="utf-8")
    summary = summarize_session(content)
    delta = extract_memory_delta(content, source=str(path.name))

    memories_added = append_memories(delta["memories_to_add"])
    decisions_added = append_decisions(delta["decisions_to_add"])

    record = {
        "session_file": str(path),
        "summary": summary,
        "delta": delta,
        "result": {
            "memories_added": memories_added,
            "decisions_added": decisions_added,
        },
        "processed_at": _now_iso(),
    }

    archive_path = _archive_session(path.name, record)
    record["archive_path"] = str(archive_path.relative_to(Path(__file__).resolve().parents[2]))
    return record
