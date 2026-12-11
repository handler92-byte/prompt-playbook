# Source notes

**Talk:** "The prompting playbook" — Margot van Laar, Applied AI Engineer,
Anthropic (London). Code w/ Claude 2026, London, 19 May 2026, 45-minute slot.
Recording published 22 May 2026, 33:48.
Session page: `claude.com/code-with-claude/session/ldn-the-prompting-playbook`
Recording: `youtube.com/watch?v=G2B0YWuJUgI`

**Stated subject:** how to apply core prompting principles to agentic systems
that plan, act and adapt.

## How this method was captured

Two passes, because the first was incomplete and that is worth recording:

1. **Slides and demo app, read frame by frame.** The spoken transcript could not
   be retrieved — YouTube gates its transcript endpoint behind a signed-in
   session, and both available browsers returned empty. So the deck and the
   on-screen demo application were read directly from the video at intervals.
   This gave the structure, the eval tables, the Cause/Change/Best-practice
   slides, the full v0→v5 result grid and both dashboard UIs.
2. **A written transcript of the talk**, which filled in what the
   slides did not carry: the prompt-hygiene detail behind v1, the harness-level
   output-contract mechanisms, the exact defective instructions behind each of
   the three failure modes, and the three-stage shape of the agentic loop.

Where the two disagree, the slides win for figures and the transcript wins for
reasoning, since the figures were read directly off the screen.

## The talk's own numbers

Both are reproduced in `examples/meridian/` and in the dashboard.

**Scenario 1 — degraded production prompt** (fictional telecom support bot),
5 tests × n=6, Sonnet 4.6:

| | control | proration | prepaid | billing_error | hotspot |
|---|---|---|---|---|---|
| v0 | 6 | 0 | 1 | 0 | 3 |
| v1 | 6 | 0 | 6 | 0 | 1 |
| v2 | 6 | 0 | 6 | 0 | 0 |
| v3 | 6 | 0 | 6 | 0 | 6 |
| v4 | 6 | 6 | 6 | 0 | 6 |
| v5 | 6 | 6 | 6 | 6 | 6 |

The v1→v2 dip on an untouched column is the evidence for the control case and
the full re-run.

**Scenario 2 — new agent from scratch** (retail staff scheduling), deterministic
checker, n=5:

| Approach | Model | Pass | Tokens | Latency |
|---|---|---|---|---|
| Simple prompt | Sonnet 4.6 | 0/5 | 1,455 | 18.5s |
| A bigger model | Opus 4.7 | 0/5 | 2,281 | 27.8s |
| Adaptive thinking | Opus 4.7 · thinking | 5/5 | 9,211 | 99.2s |
| A better prompt | Sonnet 4.6 | 2/5 | 16,000 | 190.5s |
| Generate → evaluate → repair | Sonnet 4.6 | 5/5 | 6,449 | 79.4s |

## What is ours, not the talk's

The talk gives a method. The following were added for this skill and are not
claims about what Anthropic recommends:

- the **three hard rules** framing, and the **fix ladder** ordering
- the **never edit the canonical file in place** rule, and promotion as a
  separate human step
- the **error ≠ failure** reporting rule
- the no-real-customer-data rule for eval inputs
- `run_evals.py`, `build_dashboard.py` and the `playbook.json` schema

## Fictional-content note

The customer-support case, the company, and all figures in it are the talk's own
fictional demo material, carried over as a worked example. They are not a real
company, customer or policy.
