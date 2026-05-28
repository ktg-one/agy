## Straw Hat Prompt Harness Skill

This skill defines the baseline structure for an interactive prompt harness
designed to support ADHD‑aware development workflows. It provides a
modular framework for orchestrating agents, managing memory, enforcing
execution constraints and delivering concise, actionable output.

### Purpose

The harness acts as a scaffold for autonomous coding agents (the Straw
Hat crew) to operate coherently and transparently. It encapsulates:

* **Configuration management** via `config.yaml` to control runtime
  behaviour, goals and memory settings.
* **Prompt templates** that define how agents communicate and follow
  ADHD‑aware guidelines (see `prompts/`).
* **Runtime scripts** (`runner/`) for launching the harness in
  different shells (Python, Bash, PowerShell).
* **Interactive expansion points** in `interactive/` for custom
  features like memory recall, lane management and caveman formatting.
* **Documentation** under `docs/` to guide setup and usage.

### Usage

1. Copy the `starter_harness` directory into your project.
2. Edit `config.yaml` to specify your runtime, memory endpoint and
   execution constraints.
3. Review and customise the base prompt and memory instructions.
4. Run `runner/run.sh` or `runner/run.py` to initialise the harness.
5. Implement task parsing and agent dispatch logic on top of the
   provided scaffold.

### Files and Directories

| Path | Role |
|------|------|
| `config.yaml` | Central configuration controlling runtime and goals |
| `prompts/base_prompt.txt` | Core behavioural prompt for agents |
| `prompts/memory_instructions.md` | Memory protocol and ADHD guidelines |
| `runner/run.sh` | Shell script to launch the harness |
| `runner/run.py` | Python wrapper for initialising the harness |
| `interactive/features.md` | Description of optional interactive modules |
| `docs/QUICKSTART.md` | Step‑by‑step setup instructions |

### Extending the Skill

The harness is intentionally minimalist. To build a full system:

* Create `.planning/` files (STATE, NEXT_ACTIONS, PARKING_LOT,
  AGENT_LOG) to track tasks and logs.
* Integrate an AgentMemory service for persistent context.
* Implement agent routing logic that reads tasks, scores them and
  assigns them to agents according to the research‑derived constraints.
* Introduce output post‑processing to enforce caveman formatting and
  highlight next actions.

With this skill file and associated scaffold, you have a foundation
from which to construct a robust, user‑centred prompt harness.