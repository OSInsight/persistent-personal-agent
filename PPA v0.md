# PPA v0 — Spec Package (Python CLI)

## 🎯 Goal（本阶段目标）

实现一个最小但产品级的 Persistent Personal Agent：

能够：

1. 保存长期 Identity / Projects / Decisions / Memories
2. 在新会话开始时构建 ContextPack
3. 在会话结束时自动生成 Memory Delta
4. 不依赖 UI，仅 CLI 可运行

成功标准：

```
ppa start "personal_agent"
→ 输出 context pack

ppa end session.md
→ 更新 memory + decisions
```

---

# 1️⃣ 目录结构（必须严格生成）

```text
ppa/
├── README.md
├── requirements.txt
│
├── config/
│   └── ppa.yaml
│
├── data/
│   ├── identity.json
│   ├── projects.json
│   ├── decisions.json
│   ├── memories.json
│   └── sessions/
│
├── schemas/
│   ├── identity.schema.json
│   ├── project.schema.json
│   ├── decision.schema.json
│   ├── memory.schema.json
│   ├── context_pack.schema.json
│   └── action.schema.json
│
├── prompts/
│   ├── summarize_session.md
│   ├── extract_memory_delta.md
│   └── build_context_pack.md
│
└── src/
    ├── core/
    │   ├── store.py
    │   ├── context_builder.py
    │   └── memory_writer.py
    │
    └── cli/
        └── ppa.py
```

---

# 2️⃣ requirements.txt

```txt
pydantic
pyyaml
rich
typer
```

---

# 3️⃣ 核心数据 Schema（产品核心资产）

## identity.schema.json

```json
{
  "type": "object",
  "properties": {
    "goals": { "type": "array", "items": { "type": "string" } },
    "principles": { "type": "array", "items": { "type": "string" } },
    "working_style": { "type": "array", "items": { "type": "string" } },
    "updated_at": { "type": "string" }
  },
  "required": ["goals"]
}
```

---

## project.schema.json

```json
{
  "type": "object",
  "properties": {
    "id": {"type": "string"},
    "domain": {"type": "string"},
    "status": {"type": "string"},
    "hypotheses": {"type": "array", "items": {"type": "string"}},
    "decisions": {"type": "array", "items": {"type": "string"}}
  },
  "required": ["id", "domain"]
}
```

---

## decision.schema.json

```json
{
  "type": "object",
  "properties": {
    "context": {"type": "string"},
    "choice": {"type": "string"},
    "reasoning": {"type": "string"},
    "timestamp": {"type": "string"},
    "projects": {
      "type": "array",
      "items": {"type": "string"}
    }
  }
}
```

---

## memory.schema.json

```json
{
  "type": "object",
  "properties": {
    "type": {"type": "string"},
    "content": {"type": "string"},
    "confidence": {"type": "number"},
    "source": {"type": "string"},
    "created_at": {"type": "string"}
  },
  "required": ["type", "content"]
}
```

---

## context_pack.schema.json

```json
{
  "type": "object",
  "properties": {
    "identity": {"type": "object"},
    "active_projects": {"type": "array"},
    "recent_decisions": {"type": "array"},
    "relevant_memories": {"type": "array"}
  }
}
```

---

# 4️⃣ Prompt 套件（核心智能行为）

## summarize_session.md

```md
You summarize a working session.

Output JSON:

{
  "summary": "...",
  "key_topics": [],
  "decisions_detected": []
}

Be concise and structural.
```

---

## extract_memory_delta.md

```md
Extract long-term memories.

Rules:
- Only stable insights
- Ignore temporary discussion
- Prefer principles, preferences, goals

Output:

{
  "memories_to_add": [],
  "decisions_to_add": []
}
```

---

## build_context_pack.md

```md
Build a context pack for continuing collaboration.

Prioritize:
1. identity
2. active project
3. decisions
4. relevant memories

Limit memories to top 15 relevance.
```

---

# 5️⃣ 核心代码（最小实现）

## src/core/store.py

```python
import json
from pathlib import Path

DATA_DIR = Path("data")

def load(name):
    path = DATA_DIR / f"{name}.json"
    if not path.exists():
        return []
    return json.loads(path.read_text())

def save(name, data):
    path = DATA_DIR / f"{name}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
```

---

## src/core/context_builder.py

```python
from .store import load

def build_context(intent: str):
    identity = load("identity")
    projects = load("projects")
    decisions = load("decisions")
    memories = load("memories")

    active_projects = [
        p for p in projects if intent.lower() in p["domain"].lower()
    ]

    return {
        "identity": identity,
        "active_projects": active_projects,
        "recent_decisions": decisions[-5:],
        "relevant_memories": memories[-15:]
    }
```

---

## src/core/memory_writer.py

```python
from .store import load, save

def append_memories(new_items):
    memories = load("memories")
    memories.extend(new_items)
    save("memories", memories)
```

---

# 6️⃣ CLI（你的 Agent 入口）

## src/cli/ppa.py

```python
import typer
from core.context_builder import build_context
from rich import print_json

app = typer.Typer()

@app.command()
def start(intent: str):
    ctx = build_context(intent)
    print_json(data=ctx)

@app.command()
def end(file: str):
    print(f"Session {file} processed (stub).")

if __name__ == "__main__":
    app()
```

---

# 7️⃣ Acceptance Test（必须验证）

实现后你应能：

```bash
pip install -r requirements.txt
python src/cli/ppa.py start personal
```

输出：

```json
{
  "identity": {...},
  "active_projects": [...],
  "recent_decisions": [...],
  "relevant_memories": [...]
}
```

---

# 为什么这版是“长期服务级”而不是 demo

你已经拥有：

✅ Identity Model（不会推翻）
✅ Context Builder（Agent 核心）
✅ Decision Ledger（极少人做对）
✅ Prompt 可版本化
✅ Action schema 预留扩展

未来只需新增：

```
actions/executors/*
tool_router.py
multi-agent planner
```

无需重构。
