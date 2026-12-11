# Run report — <prompt under test>

**Playbook:** `<path>` · **Model:** `<model>` · **n:** `<n>` ·
**Run:** `<date>` · **Mode:** LIVE / CACHED

## The grid

| | test 1 | test 2 | test 3 | test 4 | test 5 |
|---|---|---|---|---|---|
| v0 | | | | | |
| … | | | | | |

One line on what the grid says. Lead with any column that regressed.

## Versions

### vN — <one-line title>

**Cause.** Why the model's behaviour was reasonable given the prompt it had.
Not "the model got it wrong" — what in the prompt made it right to do that.

**Change.** The single edit. Name whether it was a prompt change, a harness
change, or a removal.

**Result.** `test X: k/n → k/n`. Every column that moved, including the ones
that moved the wrong way.

**Best practice.** The generalisable lesson, stated so it is useful to the next
prompt you write and not only to this one.

*(repeat per version)*

## Held-out set

| case | result |
|---|---|

If the held-out set is weaker than the training grid, say so here in plain
words, and do not recommend promotion.

## Errors

Any cell that failed to run, with the error. Errors are not failures and are not
counted in the grid.

## Still failing

What did not get fixed, and the current read on why. If three versions failed to
move a column, say whether this is now a decomposition problem rather than a
prompting one (SKILL.md Step 7).

## Recommendation

Which version to promote, into which file, and what remains unverified.
Promotion is the user's action, not the playbook's.
