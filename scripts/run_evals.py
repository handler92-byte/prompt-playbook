#!/usr/bin/env python
"""run_evals.py - run one prompt version against the eval set and record the grid.

Standard library only. On Windows use `python`: there `python3` can be the
Microsoft Store stub, which prints "Python", exits 0 and runs nothing.

    python run_evals.py <playbook-dir> --selftest
    python run_evals.py <playbook-dir> --version v1
    python run_evals.py <playbook-dir> --version v5 --held-out
    python run_evals.py <playbook-dir> --version v1 --dry-run

Writes results into <playbook-dir>/results.json. Never edits a prompt file and
never touches anything outside the playbook directory.

An errored cell is recorded as an ERROR, not as a failure. A broken runner is
not a failed prompt, and it must not be reported as one.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time

ENC = "utf-8"


# ---------------------------------------------------------------- io helpers

def load(path, default=None):
    if not os.path.exists(path):
        if default is None:
            sys.exit("missing file: %s" % path)
        return default
    with open(path, "r", encoding=ENC) as fh:
        return json.load(fh)


def save(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding=ENC) as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def read_text(path):
    with open(path, "r", encoding=ENC) as fh:
        return fh.read()


# ---------------------------------------------------------------- the runner

DEFAULT_RUNNER = {
    "cmd": ["claude", "-p", "--model", "{model}"],
    "stdin": "{prompt}\n\n<user_message>\n{input}\n</user_message>",
    "timeout_s": 180,
}


def invoke(runner, model, prompt, user_input):
    """Return (ok, text, err). ok=False means the RUNNER failed, not the prompt."""
    cmd = [a.format(model=model) for a in runner.get("cmd", DEFAULT_RUNNER["cmd"])]
    stdin = runner.get("stdin", DEFAULT_RUNNER["stdin"]).format(
        model=model, prompt=prompt, input=user_input
    )
    try:
        proc = subprocess.run(
            cmd,
            input=stdin.encode(ENC),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=runner.get("timeout_s", DEFAULT_RUNNER["timeout_s"]),
        )
    except FileNotFoundError:
        return False, "", "runner command not found: %s" % cmd[0]
    except subprocess.TimeoutExpired:
        return False, "", "timeout after %ss" % runner.get("timeout_s", 180)
    out = proc.stdout.decode(ENC, "replace").strip()
    if proc.returncode != 0:
        # some CLIs print their error on stdout; show it rather than a bare exit code
        return False, out, (proc.stderr.decode(ENC, "replace").strip()
                            or out[:300] or "exit %d" % proc.returncode)
    if not out:
        return False, "", "runner returned empty output"
    return True, out, ""


# ---------------------------------------------------------------- graders

def grade(test, output, playbook_dir, runner, model):
    """Return (passed, detail). Raises RuntimeError if the GRADER itself breaks."""
    g = test.get("grader") or {}
    kind = g.get("kind", "contains")
    low = output.lower()

    if kind == "contains":
        v = g["value"]
        return (v.lower() in low), v
    if kind == "not_contains":
        v = g["value"]
        return (v.lower() not in low), v
    if kind == "regex":
        m = re.search(g["value"], output, re.I | re.S)
        return bool(m), g["value"]
    if kind == "script":
        script = os.path.join(playbook_dir, g["path"])
        if not os.path.exists(script):
            raise RuntimeError("grader script missing: %s" % script)
        proc = subprocess.run(
            [sys.executable, script],
            input=output.encode(ENC),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120,
        )
        res = proc.stdout.decode(ENC, "replace").strip()
        # A script grader prints either PASS / FAIL, or a violation count.
        if res.upper().startswith("PASS"):
            return True, res
        if res.upper().startswith("FAIL"):
            return False, res
        try:
            return (int(res.split()[0]) == 0), res
        except (ValueError, IndexError):
            raise RuntimeError("grader script returned unparseable output: %r" % res[:120])
    if kind == "model":
        judge = (
            "You are grading one output against one criterion. Answer with a "
            "single word, PASS or FAIL, and nothing else.\n\n"
            "<criterion>\n%s\n</criterion>\n\n<output>\n%s\n</output>"
            % (g["criterion"], output)
        )
        ok, text, err = invoke(runner, g.get("model", model), judge, "")
        if not ok:
            raise RuntimeError("model grader failed: %s" % err)
        verdict = text.strip().upper()
        if verdict.startswith("PASS"):
            return True, "model:PASS"
        if verdict.startswith("FAIL"):
            return False, "model:FAIL"
        raise RuntimeError("model grader gave no verdict: %r" % text[:120])

    raise RuntimeError("unknown grader kind: %s" % kind)


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("playbook_dir")
    ap.add_argument("--version", help="version id, e.g. v1")
    ap.add_argument("--held-out", action="store_true", help="run the held-out set")
    ap.add_argument("--selftest", action="store_true",
                    help="prove the runner works before spending a grid")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, run nothing")
    args = ap.parse_args()

    d = os.path.abspath(args.playbook_dir)
    pb = load(os.path.join(d, "playbook.json"))
    runner = pb.get("runner", DEFAULT_RUNNER)
    model = pb.get("model", "claude-sonnet-4-6")
    n = int(pb.get("n", 6))

    if args.selftest:
        ok, text, err = invoke(runner, model, "Reply with exactly: runner ok", "")
        if not ok:
            sys.exit("SELFTEST FAILED - %s\n"
                     "Fix the 'runner' block in playbook.json before running a grid."
                     % err)
        print("SELFTEST OK - runner replied: %s" % text[:80])
        return

    if not args.version:
        sys.exit("--version is required (or use --selftest)")

    versions = {v["id"]: v for v in pb["versions"]}
    if args.version not in versions:
        sys.exit("unknown version %s (have: %s)"
                 % (args.version, ", ".join(versions)))
    ver = versions[args.version]
    tests = pb["held_out"] if args.held_out else pb["tests"]
    setname = "held_out" if args.held_out else "training"

    prompt_path = os.path.join(d, pb.get("prompt_dir", "prompts"), ver["file"])
    if not os.path.exists(prompt_path):
        sys.exit("prompt file not found: %s" % prompt_path)
    prompt = read_text(prompt_path)

    if args.dry_run:
        print("DRY RUN - would execute %d cells (%d tests x n=%d)"
              % (len(tests) * n, len(tests), n))
        print("  version : %s  (%s, %d chars)" % (ver["id"], ver["file"], len(prompt)))
        print("  set     : %s" % setname)
        print("  model   : %s" % model)
        for t in tests:
            print("  - %-16s grader=%s" % (t["name"], (t.get("grader") or {}).get("kind")))
        return

    results = load(os.path.join(d, "results.json"),
                   {"meta": {}, "training": {}, "held_out": {}})
    results.setdefault(setname, {})
    row = {}
    started = time.time()

    for t in tests:
        marks, errors = [], []
        for i in range(n):
            ok, out, err = invoke(runner, model, prompt, t["input"])
            if not ok:
                errors.append(err)
                continue
            try:
                passed, _ = grade(t, out, d, runner, model)
            except RuntimeError as exc:
                errors.append(str(exc))
                continue
            marks.append(bool(passed))
        row[t["id"]] = {
            "pass": sum(1 for m in marks if m),
            "n": n,
            "ran": len(marks),
            "marks": marks,
            "errors": errors,
        }
        flag = "  ERRORS=%d" % len(errors) if errors else ""
        print("  %-16s %d/%d%s" % (t["name"], row[t["id"]]["pass"], n, flag))

    results[setname][ver["id"]] = row
    results["meta"] = {
        "model": model, "n": n,
        "last_run": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "last_version": ver["id"], "last_set": setname,
        "live": True,
        "elapsed_s": round(time.time() - started, 1),
    }
    save(os.path.join(d, "results.json"), results)

    total_err = sum(len(c["errors"]) for c in row.values())
    print("\n%s %s: %d/%d cells passed, %d errors, %.1fs"
          % (ver["id"], setname,
             sum(c["pass"] for c in row.values()), len(tests) * n,
             total_err, time.time() - started))
    if total_err:
        print("ERRORS PRESENT - these are NOT failures. Do not read the grid as "
              "a prompt result until they are resolved.")


if __name__ == "__main__":
    main()
