# Straw Hat Prompt Harness – Quickstart Guide

Welcome to the Straw Hat Prompt Harness! This document walks you
through the minimum steps to get a working starter up and running.

## 1. Prepare your environment

1. Ensure you have a suitable runtime installed. Supported options are:
   * Python 3.8+ (default)
   * Bash (Unix shells)
   * PowerShell (Windows)
2. Install the `PyYAML` package if using the Python runner:

   ```bash
   pip install pyyaml
   ```

3. (Optional) Provision an AgentMemory service if you want memory
   recall/injection. Set `memory.url` in `config.yaml` accordingly.

## 2. Explore the project layout

The repository is organised as follows:

| Path                         | Purpose |
|------------------------------|--------|
| `config.yaml`                | Central configuration with runtime and goals |
| `prompts/base_prompt.txt`    | Core prompt guiding agent behaviour |
| `prompts/memory_instructions.md` | Memory protocol and ADHD guidelines |
| `runner/run.py`              | Python entry point (reads config and prints info) |
| `runner/run.sh`              | Bash wrapper for selecting the correct runtime |
| `interactive/features.md`    | Description of optional interactive modules |
| `docs/QUICKSTART.md`         | This guide |

Additional planning files (e.g. `.planning/STATE.md`, `.planning/NEXT_ACTIONS.md`) are not created by default. Create them when you start managing tasks.

## 3. Configure the harness

Open `config.yaml` and set the following:

* `environment`: choose `python`, `bash` or `ps1` depending on your desired runtime.
* Under `memory.url`, supply the URL of your AgentMemory service if using one. Set `inject_context` to `false` to disable memory injection.
* Adjust `execution.max_active_lanes` if you need more or fewer concurrent workstreams (recommended value: 4 per ADHD research). Leave `atomic_task: true` to enforce single‑task execution.

## 4. Run the harness

From the root of the `starter_harness` directory, execute:

```bash
chmod +x runner/run.sh
./runner/run.sh
```

The script reads `config.yaml` and delegates to the appropriate runner. For the Python runner, you can also run:

```bash
python3 runner/run.py config.yaml
```

You should see an introduction message and a list of configured goals. Extend `run.py` to integrate memory calls, execute tasks and enforce harness rules.

## 5. Next steps

1. Create `.planning/STATE.md`, `.planning/NEXT_ACTIONS.md`, `.planning/PARKING_LOT.md` and `.planning/AGENT_LOG.md` as needed. Use these files to track active lanes, queue tasks and log agent activities.
2. Write custom scripts or controllers to parse incoming tasks, allocate them to agents and apply the lane limiter.
3. Populate `prompts/memory_instructions.md` with your own memory and ADHD handling instructions if you wish to override the defaults.
4. Use the modular structure under `interactive/` to add features such as automatic log formatting or memory recall integration.

That’s it! You now have a working starter harness that you can expand into a full‑featured agent orchestration system.