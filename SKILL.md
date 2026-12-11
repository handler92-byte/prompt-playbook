---
name: prompt-playbook
description: >-
  Improve a prompt, a skill file or an agent against a fixed eval set, one
  change at a time, with a version grid that shows exactly what each change
  fixed and what it broke. Use this whenever a prompt or skill is misbehaving,
  whenever a model migration is suspected of causing a regression, or whenever a
  new agent is being built from a blank page. Trigger on: "this skill keeps
  getting X wrong", "did the new model break this", "is this prompt better",
  "tune the classifier", "build an eval for this", "why is it over-cautious",
  "it stopped escalating", "run the playbook on this prompt", "set up a test
  set for this skill", or any request to make a prompt more reliable. Also use it
  BEFORE editing a skill file that is already in production, so the edit has a
  baseline to be judged against.
---

# Prompt playbook — eval-driven prompt and agent improvement

Method adapted from **"The prompting playbook"**, Margot van Laar, Anthropic,
Code w/ Claude 2026 (London, 19.5.2026). Source notes in
`references/source-notes.md`. Everything below is the method written as a skill
Claude can follow. It is an independent adaptation, not affiliated with or
endorsed by Anthropic or the speaker.

The output of a run is a **version grid**: rows are prompt versions, columns are
test cases, each cell is `k/n` passes. The grid is the deliverable. A change
that cannot be shown on the grid did not happen.

---

## THREE HARD RULES (read first)

1. **NO EVAL, NO EDIT.** Do not change a production prompt or skill file before
   a baseline grid exists for it. Without a baseline you cannot answer "is this
   better?", only "does this feel better". If the user asks for an edit and no
   eval set exists, build the eval set first — it is 5 cases and twenty minutes.

2. **ONE CHANGE PER VERSION, FULL RE-RUN EVERY TIME.** Never bundle two fixes
   into one version; you lose the attribution and cannot revert cleanly. Always
   re-run the **whole** set, never just the test you were fixing — in the source
   talk, the fix that repaired one case silently destroyed another
   (`3/6 → 1/6 → 0/6` on an untouched column over two versions).

3. **INSTRUCTIONS DO NOT ADD CAPABILITIES — TOOLS AND STRUCTURE DO.** When a
   failure needs addressing, prefer adding a field, a tool, a criterion, a
   harness control or a separate model call. Do not add `NEVER…`, `CRITICAL…`,
   `ALWAYS…` or another ban-list line. In the source talk,
   *"Critical: always calculate prorated amounts correctly"* did nothing,
   because telling a model that arithmetic is critical does not give it
   arithmetic; a `calculate_proration` tool executing deterministically in code
   fixed it in one version. Exhortation is what produced the prompt you are now
   repairing.

---

## When to use it

| Situation | Example |
|---|---|
| A production prompt degrading after a model or harness change | a support or drafting skill after a model migration |
| A filter or classifier with a known, reproducible wrong answer | a news filter scoring topic relevance rather than recency |
| A rule table whose false-positive rate is measurable | alert rules checked against a log of human decisions |
| A new agent being built from a blank page | a new skill, before it is let near a real case |

---

## Workflow

### Step 0 — Scope and permissions
State which prompt file is under test by **path**, and confirm it is a copy
under the playbook folder, not the live file. The playbook **never edits the
canonical skill in place**. Versions live in `<playbook>/prompts/vN.txt`; the
canonical file is only touched at the very end, by the user, once a version has
won on the grid.

An eval run is read-only on every live system: no customer-facing sends, no
writes to production data, no automation edits. It is allowed to call the model
and nothing else.

### Step 1 — Build the eval set (5–10 cases)
Per `references/eval-set-design.md`. Every set must contain, at minimum:

- **a control** that should always pass — this is what catches a fix that breaks
  something it did not touch. A set with no control is not an eval set.
- **the known failures** — the specific inputs that have gone wrong before.
  Take them from the area's log, not from imagination.
- **a must-escalate / must-refuse case** — something the prompt should decline
  or hand to a human.
- **an over-caution case** — something it should answer plainly and has started
  hedging about. Defensive patches accumulate; this is the column that exposes
  them.

Each case gets a **one-line pass criterion** a script or a model grader can
check. If you cannot write the criterion in one line, the case is too vague —
split it.

Prefer a **deterministic grader** (substring, regex, a checker script) over a
model grader wherever the criterion allows it. Deterministic graders do not
drift between runs, and the source talk's strongest result came from a
deterministic checker.

Write them into `playbook.json`. Fix the set. **Do not edit the eval set and the
prompt in the same run** — if the set moves, the grid means nothing.

### Step 2 — Baseline
Run the full set against the current prompt as `v0`:

```
python scripts/run_evals.py <playbook-dir> --version v0
```

`n` is the number of runs per cell; 5–6 is enough to see a real effect and cheap
enough to re-run every version. Small sample sizes are fine because you are
looking for large effects — if a change needs n=50 to detect, it is not the
change you are looking for.

Record the grid. **If v0 is already green everywhere, the eval set is too easy**
— go back to Step 1 and find the cases that actually fail.

### Step 3 — Read the failures, name the failure *mode*
Read the actual outputs, not just the pass/fail. For each failing column, write
down what the model did and **why the prompt made it reasonable**. Then ask the
question that matters: *how does this generalise beyond this one test case?* You
are fixing a mode, not a row.

The catalogue of modes seen so far is in `references/failure-modes.md`. Check it
before inventing a new diagnosis — four of them recur constantly:

- a **defensive patch** read by the model as a top-level objective
- a **missing method** that no amount of emphasis supplies
- a **one-sided cost** stated in the prompt, so the model optimises only that one
- an **absent output contract**, so the shape varies run to run

### Step 4 — Change one thing
Copy `vN.txt` to `vN+1.txt`, make exactly one change, and record it in
`playbook.json` as a `change` block with three fields, the structure the source
talk used for every fix:

```json
"change": {
  "cause":         "why the model's behaviour was reasonable given the prompt",
  "summary":       "the single edit, in one line",
  "best_practice": "the generalisable lesson, for the next prompt"
}
```

#### The fix ladder — work down it, never skip to the bottom

This is the order the source talk's five versions actually went in, and it is
the order to keep. The cheap structural fixes at the top resolve more columns
than anything below them.

1. **Hygiene.** Before diagnosing anything subtle, clean the prompt. Strip false
   personas (a support bot claiming to be human), remove scraped-page debris
   (nav headers, hero-image captions, cookie notices, "related articles"
   blocks), and break the monolithic wall of text into labelled sections with
   XML tags — `<role>`, `<guidelines>`, `<policy>`, `<tone_of_voice>`, `<data>`.
   **The rule of thumb: if a human reading the prompt cannot tell data from
   policy from guidelines, the model cannot either.** In the talk this one
   version produced an immediate jump on policy handling.
2. **Output contract.** Make the shape explicit and enforce it in the harness
   rather than asking nicely in prose: clear delimiters, a designated
   `<response>` block, a **stop sequence on the closing tag**, or native
   structured output. An instruction to "always reply in this format" is a
   request; a stop sequence is a guarantee.
3. **Remove a stale patch.** Deleting a defensive instruction added for an older
   model is a legitimate — often the best — change. Prompts get worse by
   accretion, and a ban written when models hallucinated freely now reads to a
   strongly instruction-following model as a top-level objective.
4. **Give the harness the job.** A tool, a retrieved field, a deterministic
   pre-computation. Define the tool schema in the API and run the logic in code.
   A harness change counts as the version's one change.
5. **Give it room to think.** A `<reasoning>` field before the answer field is
   cheaper and more general than any instruction about being careful.
6. **Only then**, add instruction text — and make it two-sided. Give trade-offs
   and decision criteria, not a prohibition. If you state a cost, state the cost
   of the opposite error too, or the model will optimise the single number you
   gave it.

### Step 5 — Re-run the full set
```
python scripts/run_evals.py <playbook-dir> --version v1
```
Compare against the previous row. Three outcomes, and all three are findings:

- **target fixed, nothing else moved** — keep it, go to Step 3.
- **target fixed, something else regressed** — this is the normal case. Do not
  stack the next fix on top. Understand the interaction first; usually the new
  instruction is competing with an older one that should go.
- **target unchanged** — revert. A change that moved nothing is not neutral, it
  is one more line for the next person to reverse-engineer.

### Step 6 — Stop condition, and the held-out set
Stop when the grid is green. Then run the **held-out set** — cases the prompt
was never tuned against:

```
python scripts/run_evals.py <playbook-dir> --held-out --version v5
```

A green training grid with a failing held-out set means you fitted the tests,
not the task. Say so plainly rather than shipping it.

### Step 7 — When prompting is the wrong tool
If three versions in a row fail to move a column, stop prompting. The source
talk measured five approaches to one hard task; the ranking was not what the
instinct says:

| Approach | Pass | Tokens | Latency |
|---|---|---|---|
| Simple prompt | 0/5 | 1,455 | 18.5s |
| A bigger model | 0/5 | 2,281 | 27.8s |
| Adaptive thinking | 5/5 | 9,211 | 99.2s |
| **A better prompt** | **2/5** | **16,000** | **190.5s** |
| **Generate → evaluate → repair** | **5/5** | **6,449** | **79.4s** |

Writing a better prompt was the **second-worst** option and the most expensive —
told to self-check inside one monolithic prompt, the model ran out of output
tokens before it finished the task. A generate → evaluate → repair loop on the
*small* model matched the big thinking model at a third of the tokens.

**The decomposition, as three focused prompts rather than one big one:**

| Stage | Job |
|---|---|
| **Generator** | Produce a first draft. Keep this prompt minimal — it is not where the quality comes from. |
| **Evaluator** | Audit the draft against the rules **one at a time**, and cite each violation with the evidence for it. A programmatic checker is best where the rules are hard constraints. |
| **Repair** | Take the flagged violations and make surgical corrections — not a rewrite. |

Two things this buys that a single prompt cannot:

- **Token efficiency.** Each stage has a small, bounded job, so none of them has
  to hold the whole problem in one output.
- **Soft constraints at runtime.** With a model-based evaluator you can add a
  fuzzy rule — a preference, an exception, a this-week-only constraint — by
  passing it to the evaluator, with no change to the generator and no new code
  in the checker. Hard-coded rules cannot do this.

So when a column will not move: give the model a checker and let it repair;
split one prompt into separate model calls (classify-then-act,
plan-then-execute); move the hard part into a tool. Do not reach for a bigger
model first — on this evidence it buys the least.

### Step 8 — Write it up and promote
Produce the run report (`references/report-template.md`): the grid, one
Cause / Change / Best practice block per version, the held-out result, and what
is still failing. Then:

- rebuild the dashboard: `python scripts/build_dashboard.py <playbook-dir>`
- **the user promotes the winning version into the canonical file.** The
  playbook does not edit a live skill. State which file, which version, and what
  the held-out set said.
- append the best-practice lines to the area's own log, so the next prompt in
  this area starts from them.

---

## Guardrails

- **Never edit the canonical skill or prompt in place.** Versions are copies.
- **Never change the eval set and the prompt in the same version.**
- **Never report a grid from a partial run.** If a cell errored, show it as an
  error, not as a failure — a broken runner is not a failed prompt.
- **Never claim an improvement from one run.** `n=1` is an anecdote.
- **Cache honestly.** `--cached` replays stored results; the dashboard must show
  `CACHED` when it is not live. Never present cached numbers as a fresh run.
- **No real customer data in an eval set.** Use the synthetic demo case or redacted
  fixtures. Eval inputs end up in a dashboard and a report.

## Ask vs infer
Ask for: which prompt file, and what the known failures are. Infer: the control
case, the grader kind, the version numbering. Never invent a known failure — if
the user cannot name one and the logs show none, say the eval set has no
evidence behind it yet.

## Files
- `references/eval-set-design.md` — building the set, grader kinds, `n`
- `references/failure-modes.md` — the recurring modes and their fixes
- `references/report-template.md` — the run report
- `references/source-notes.md` — what came from the talk, and what did not
- `scripts/run_evals.py` — runs the grid, writes `results.json`
- `scripts/build_dashboard.py` — renders the dashboard from the JSON
- `examples/meridian/` — the source talk's own case, seeded, as a worked example
