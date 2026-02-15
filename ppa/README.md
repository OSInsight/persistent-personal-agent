# PPA v0 (Python CLI)

Minimal but production-oriented Persistent Personal Agent.

## Features

- Persistent stores for identity, projects, decisions, and long-term memories.
- `ppa start <intent>` builds a structured ContextPack.
- `ppa end <session-file>` summarizes a session and writes memory/decision deltas.
- Prompt and schema assets are versioned as files.

## Install

```bash
pip install -r requirements.txt
```

## Run

```bash
python src/cli/ppa.py start personal_agent
python src/cli/ppa.py end session.md
```

## Session note conventions for memory extraction

Use explicit prefixes in your session file to maximize extraction quality:

- `goal: ...`
- `principle: ...`
- `preference: ...`
- `working_style: ...`
- `decision: ...`

## Data files

- `data/identity.json`
- `data/projects.json`
- `data/decisions.json`
- `data/memories.json`
- `data/sessions/*.json` (archived processing records)
