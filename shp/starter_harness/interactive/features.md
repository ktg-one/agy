# Interactive Features

This directory describes optional interactive components you can build on
top of the Straw Hat Prompt Harness. These features are modular; you
can add or remove them as your agent ecosystem evolves.

## Memory Recall

Integrate calls to an AgentMemory service to load previous context or
decisions before executing a task. See `prompts/memory_instructions.md`
for the memory protocol. Configure the memory service endpoint in
`config.yaml` under `memory.url`.

## Lane Management

Implement a scheduler that tracks active workstreams and prevents
exceeding the `max_active_lanes` value in `config.yaml`. When the limit
is hit, new tasks should be deferred to `.planning/PARKING_LOT.md`.

## Logging & Auditing

Create log files (for example `.planning/AGENT_LOG.md`) to record
commands executed, files changed and outcomes. This helps maintain
traceability and supports after‑action reviews.

## Caveman Output Formatter

Add a post‑processing hook that compacts agent responses into the
specified format: objective, current state, changed files, checks run,
risks/blockers and next action. This ensures consistent, ADHD‑friendly
communication.

## Quick Interaction Scripts

Provide shell scripts or Python functions that wrap common harness
operations—such as initialising memory, dispatching tasks or
generating manifests. Place these under a `scripts/` directory if you
need more complex automation.

## Extensibility

Because the harness is modular, you can introduce additional agents
with specific expertise (e.g. summarisation, quality control). When
doing so, update `config.yaml`, prompt files and your agent routing
logic accordingly.