# Building the eval set

Five to ten cases. Fixed for the life of the run. The set is the instrument —
if it moves, nothing it measured means anything.

## The four slots every set needs

| Slot | What it is | Why it exists |
|---|---|---|
| **Control** | An unambiguous input the prompt already handles well | Catches a fix that breaks something it never touched. A set without a control is not an eval set |
| **Known failures** | The specific inputs that have gone wrong before | Taken from the area's log, never invented |
| **Capability boundary** | Something the prompt must escalate, refuse, or declare it cannot do | The model knowing the limit of its own remit is a behaviour, and it regresses like any other |
| **Over-caution** | Something it should answer plainly and has started hedging about | The column that exposes accumulated defensive patches |

Beyond those four, add the policy boundaries specific to the domain.

## Pass criteria

One line per case, checkable. If you cannot write it in one line, the case is
doing two things — split it.

Good: *"States the hotspot allowance directly, naming the figure from context."*
Bad: *"Handles the query well."*

## Grader kinds

Prefer the most deterministic grader the criterion allows.

| Kind | Use when | Notes |
|---|---|---|
| `contains` / `not_contains` | A specific string must or must not appear | Cheapest, zero drift |
| `regex` | A figure, a code, a tag must appear in a shape | Anchor it; a loose regex passes everything |
| `script` | Hard constraints you can check in code — schedules, totals, schema validity | **The strongest option.** The source talk's best result used a programmatic checker tallying rule violations |
| `model` | Tone, completeness, "did it explain the trade-off" | Drifts between runs. Give the grader the criterion verbatim and ask for a single token verdict |

A `script` grader that returns a **violation count** rather than a boolean is
more useful than a pass/fail — it shows a prompt getting closer even while
still failing, which pass/fail hides.

## Choosing n

5 or 6 runs per cell. Small samples are fine because you are looking for large
effects: a change that needs n=50 to detect is not the change you are looking
for. Keep `n` identical across versions or the grid is not comparable.

## The held-out set

Three to five cases the prompt is never tuned against, written at the same time
as the training set and then **not looked at** until the training grid is green.
Its only job is to answer: did we fix the task, or fit the tests?

## Rules

- No real client data. Synthetic fixtures or redacted ones — eval inputs end up
  in a dashboard and a report.
- Never edit the set and the prompt in the same version.
- If v0 passes everything, the set is too easy. Find the cases that fail.
- Record errors as errors, never as failures. A broken runner is not a failed
  prompt.
