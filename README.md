# prompt-playbook

**Download:** [prompt-playbook.skill](https://github.com/handler92-byte/prompt-playbook/raw/main/download/prompt-playbook.skill)

A Claude skill for fixing a prompt the way you would fix code: against a fixed test set,
one change at a time, with a grid that shows what each change fixed and what it broke.

```
        control  proration  prepaid  billing_error  hotspot
v0        6/6       0/6       1/6        0/6          3/6
v1        6/6       0/6       6/6        0/6          1/6   <- a fix that broke a column it never touched
...
v5        6/6       6/6       6/6        6/6          6/6
```

The grid is the deliverable. A change that cannot be shown on it did not happen.

## What it makes Claude do

- **No eval, no edit.** Build 5 to 10 test cases first: a control, the known failures, a case
  it must refuse or escalate, and a case it has started hedging on.
- **One change per version, full re-run every time.** Never two fixes in one version, never
  re-run only the test you were fixing.
- **Work down a fix ladder:** clean the prompt, enforce the output shape in the harness,
  delete stale defensive lines, give the hard part to a tool, give it room to think, and only
  then add instruction text.
- **Check a held-out set** it was never tuned on before calling a version done.
- **Never edit the live prompt.** Versions are copies; you promote the winner yourself.

## Install

**Claude app (Cowork or chat):** download [prompt-playbook.skill](https://github.com/handler92-byte/prompt-playbook/raw/main/download/prompt-playbook.skill), open
https://claude.ai/plugins, click **Add** → **Upload plugin** and choose the file. The desktop
app picks it up within a few minutes.

**Claude Code:** copy this folder to `~/.claude/skills/prompt-playbook/`.

Then ask Claude something like *"this prompt keeps getting X wrong, run the playbook on it"*.

## The scripts

Python 3.10+, standard library only.

```
python scripts/run_evals.py <playbook-dir> --selftest
python scripts/run_evals.py <playbook-dir> --version v1
python scripts/run_evals.py <playbook-dir> --version v5 --held-out
python scripts/build_dashboard.py <playbook-dir>
python scripts/package_skill.py --skill-dir <any-skill-folder> --check
```

`run_evals.py` calls the model through the command in `playbook.json` (by default
`claude -p`), records each cell as pass, fail or error, and writes `results.json`.
`build_dashboard.py` turns that into a single HTML page. `package_skill.py` builds a `.skill`
bundle and refuses one the uploader would reject.

## Worked example

`examples/meridian/` is a fictional phone-company support bot taken through six versions.
Its result grid is the one shown in the source talk. The prompt files are new reconstructions
written to reproduce the same defects, not copies of the talk's prompt. Build its dashboard
with `python scripts/build_dashboard.py examples/meridian`.

## Source and credit

The method is adapted from the talk "The prompting playbook" by Margot van Laar (Anthropic),
Code w/ Claude 2026, London. `references/source-notes.md` separates what came from the talk
from what was added here. This is an independent adaptation, not affiliated with or endorsed
by Anthropic or the speaker.

## Author

Made by Menachem Handler. More of what I build with Claude, including my organization drawn
as a subway map, is on my Claude Explore profile:
[claude.ai/u/menachemhandler](https://claude.ai/u/menachemhandler).

## Licence

MIT. See [LICENSE](LICENSE).
