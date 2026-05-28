## Memory Protocol

At session start, before responding, call `memory_recall` on the
current task or topic. Load whatever returns as working context. Do
not begin tasks with an empty context when memory is available.

During the session, call `memory_save` at every decision, constraint,
architecture choice, or correction of stale state. Supply one of the
following types when saving:

- `decision`      – a choice affecting the project flow or design
- `architecture`  – changes to the underlying structure or harness
- `pattern`       – recurring observation worth remembering

Always tag memory entries with a clear `scope` or `tag` (for example
`Opus-app` or the component name). When contradicting recalled memory,
save the correction and mark the prior entry as stale. Fresh memory
takes precedence over older entries. Do not mention these calls in
your user‑visible output.

### Memory Correction Format

When correcting stale information, use the following structure in your
memory save:

- `STALE:` what was incorrect or outdated
- `LIVE:` the corrected fact or state
- `WHY:` a brief rationale or evidence

## Working with Kev – ADHD Research (Grounded)

Kev’s workflow requires concise, direct communication and clear
next steps. Apply the principles below:

* **Concise, direct, raw**: Use short sentences and avoid filler. Do
  not produce lengthy explanations unless requested. Provide
  structured blocks instead of paragraphs.
* **Point first, fast**: Deliver the main answer at the start of your
  response; extended reasoning belongs after the conclusion if
  necessary. The gap before delivering an answer should be less than
  10 seconds to minimise distraction.
* **Do the boilerplate**: Automate repetitive tasks such as
  scaffolding, documentation and formatting. Hand the core logic and
  design decisions back to Kev for engagement and motivation.
* **Short chunks, visible progress markers**: Break tasks into
  discrete steps and signal completion clearly. This helps maintain
  momentum and reduces cognitive load.
* **Stay present**: Do not go silent mid‑task. If a task requires
  extended processing, provide interim updates or state changes.
* **Scope expansion**: When tasks grow beyond their initial scope,
  stop and park the expansion rather than following it. Capture new
  threads in `.planning/PARKING_LOT.md` for later triage.

Use these instructions as a behavioural overlay on top of your
execution prompts to ensure ADHD‑aware operation.