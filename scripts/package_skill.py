#!/usr/bin/env python
r"""package_skill.py - build an installable .skill bundle, and refuse to build an invalid one.

    python scripts/package_skill.py                              # this skill
    python scripts/package_skill.py --skill-dir <path-to-skill>  # any other skill folder
    python scripts/package_skill.py --skill-dir <path> --check   # validate only
    python scripts/package_skill.py --skill-dir <path> --out <file.skill>

Bundle shape (matches the existing registered bundles):
    <skill-name>/SKILL.md
    <skill-name>/references/...  scripts/...  examples/...

The Desktop skills uploader rejects a bundle whose SKILL.md description contains
XML tags - a `<placeholder>` in a trigger phrase is enough to fail it, and the
error arrives only after you have uploaded. This script applies that rule, and
the rest of the uploader's stated requirements, BEFORE writing the zip:

  - a SKILL.md must exist at the bundle root
  - its frontmatter must be YAML carrying `name` and `description`
  - the description must contain no XML tags

Validation reads the file back OUT OF THE ZIP, so what is checked is exactly
what the uploader will see.

Shared files (changed 17.11.2026). A skill that references `../_shared/...` gets
the `_shared` folder that sits beside it EMBEDDED in its bundle as
`<skill-name>/_shared/...`, and `../_shared/` is rewritten to `_shared/` in the
bundled text (the files on disk are not touched). Until 16.11.2026 the dependency
was met by `_shared` sitting beside the skill in the Cowork skills folder; the
Claude app now keeps every uploaded skill as its own plugin, so nothing can sit
beside it. `--no-shared` switches the embedding off. `_backup`, `runs`,
`__pycache__` folders and `*.bak-*` files never enter a bundle, so a skill can be
packaged straight from its canonical folder.
"""

import argparse
import os
import re
import sys
import zipfile

EXCLUDE_FILES = {"MIRROR.md", "README.md", ".gitignore"}  # README.md is for GitHub readers, not part of the skill
# _backup / runs: working material beside a skill, never part of what is uploaded (17.11.2026)
EXCLUDE_DIRS = {"__pycache__", "_backup", "runs", "download", ".git"}
EXCLUDE_FILE_RX = re.compile(r"\.bak(-|$)|\.pyc$")
TEXTISH = {".md", ".txt", ".py", ".json", ".yaml", ".yml"}

TAG = re.compile(r"<[^>\s][^>]*>")
SHARED_REF = re.compile(r"_shared[/\\][\w.-]+")
SHARED_TARGET = re.compile(r"_shared[/\\]([\w-]+(?:\.[\w-]+)*(?:[/\\][\w-]+(?:\.[\w-]+)*)*)")
SHARED_UP = re.compile(r"\.\.([/\\])_shared\1")
# only prose points at shared files; a script that merely mentions the word (this one) must not count
SHARED_IN = {".md", ".txt"}
NO_SHARED = False


def parse_frontmatter(text):
    if not text.startswith("---"):
        raise ValueError("SKILL.md does not open with a '---' frontmatter block")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("SKILL.md frontmatter is not closed with '---'")
    return parts[1]


def field(fm, key):
    """Return a scalar, folded-block, or quoted YAML value for `key`."""
    m = re.search(r"^%s:\s*[>|]-?\s*\n(.*?)(?=\n\S|\Z)" % key, fm, re.S | re.M)
    if m:
        return " ".join(l.strip() for l in m.group(1).splitlines() if l.strip())
    m = re.search(r"^%s:\s*(.+)$" % key, fm, re.M)
    if m:
        return m.group(1).strip().strip("'\"")
    return None


def validate(skill_md_text):
    """Return a list of problems. Empty list means the uploader should accept it."""
    try:
        fm = parse_frontmatter(skill_md_text)
    except ValueError as exc:
        return [str(exc)]

    problems = []
    name = field(fm, "name")
    desc = field(fm, "description")

    if not name:
        problems.append("frontmatter has no `name`")
    if not desc:
        problems.append("frontmatter has no `description`")
        return problems

    tags = TAG.findall(desc)
    if tags:
        problems.append(
            "description contains XML tags, which the uploader rejects: %s  "
            "- rewrite the placeholder without angle brackets" % ", ".join(sorted(set(tags)))
        )
    return problems


def collect(skill_dir):
    """Files to bundle, as (abs_path, rel_posix_path)."""
    out = []
    for root, dirs, files in os.walk(skill_dir):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for f in sorted(files):
            if f in EXCLUDE_FILES or EXCLUDE_FILE_RX.search(f):
                continue
            full = os.path.join(root, f)
            out.append((full, os.path.relpath(full, skill_dir).replace(os.sep, "/")))
    return out


def shared_refs(members):
    """Which bundled files reference ../_shared/, and which targets they want."""
    found = {}
    for full, rel in members:
        if os.path.splitext(full)[1].lower() not in SHARED_IN:
            continue
        try:
            text = open(full, encoding="utf-8").read()
        except (UnicodeDecodeError, OSError):
            continue
        hits = sorted(set(SHARED_REF.findall(text)))
        if hits:
            found[rel] = [h.replace("\\", "/") for h in hits]
    return found


def build_members(skill_dir, embed_shared=True, shared_dir=None):
    """What the bundle will hold, as ([(rel_posix_path, bytes)], info).

    17.11.2026 - the shared folder travels INSIDE the bundle. Since the Claude app update of 16.11.2026
    every uploaded skill is its own plugin, so nothing can sit "beside" it any more. When the skill's text
    references `_shared/...` and a `_shared` folder sits next to the skill folder (or is given), its files
    are added as `<skill>/_shared/...` and `../_shared/` in the bundled text is rewritten to `_shared/`.
    The canonical files on disk are not touched: they keep `../_shared/`, which is right for them.
    info: {"embedded": [...], "rewritten": [...], "missing": [...], "note": str}"""
    skill_dir = os.path.abspath(skill_dir)
    members = collect(skill_dir)
    info = {"embedded": [], "rewritten": [], "missing": [], "note": ""}
    refs = shared_refs(members)
    shared = shared_dir or os.path.join(os.path.dirname(skill_dir.rstrip(os.sep)), "_shared")
    do_embed = bool(refs) and embed_shared and os.path.isdir(shared)
    if refs and not do_embed:
        info["note"] = ("references _shared but no _shared folder was embedded (%s)"
                        % ("embedding switched off" if not embed_shared else "none found beside the skill"))
    if do_embed and os.path.isdir(os.path.join(skill_dir, "_shared")):
        do_embed = False
        info["note"] = "the skill already has its own _shared folder; nothing embedded"
    out = []
    for full, rel in members:
        data = open(full, "rb").read()
        if do_embed and os.path.splitext(full)[1].lower() in SHARED_IN:
            try:
                text = data.decode("utf-8")
                new = SHARED_UP.sub(lambda m: "_shared" + m.group(1), text)
                if new != text:
                    data = new.encode("utf-8")
                    info["rewritten"].append(rel)
            except UnicodeDecodeError:
                pass
        out.append((rel, data))
    if do_embed:
        for full, rel in collect(shared):
            out.append(("_shared/" + rel, open(full, "rb").read()))
            info["embedded"].append("_shared/" + rel)
        have = {rel for rel, _ in out}
        for rel, data in out:
            if rel.startswith("_shared/") or os.path.splitext(rel)[1].lower() not in SHARED_IN:
                continue
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                continue
            for t in set(SHARED_TARGET.findall(text)):
                t = "_shared/" + t.replace("\\", "/")
                if t not in have and not any(h.startswith(t + "/") for h in have):
                    info["missing"].append("%s (from %s)" % (t, rel))
    return out, info


def package(skill_dir, out_path, check_only):
    skill_dir = os.path.abspath(skill_dir)
    name = os.path.basename(skill_dir.rstrip(os.sep))
    skill_md = os.path.join(skill_dir, "SKILL.md")

    print("== %s" % name)
    if not os.path.isdir(skill_dir):
        print("   FAIL  not a directory: %s" % skill_dir)
        return False
    if not os.path.exists(skill_md):
        print("   FAIL  no SKILL.md in %s" % skill_dir)
        return False

    problems = validate(open(skill_md, encoding="utf-8").read())
    if problems:
        print("   FAIL  the uploader would reject this bundle:")
        for p in problems:
            print("         - %s" % p)
        return False

    members, info = build_members(skill_dir, embed_shared=not NO_SHARED)
    if info["embedded"]:
        print("   NOTE  shared files travel inside the bundle: %d file(s) under _shared/, "
              "`../_shared/` rewritten in %s" % (len(info["embedded"]), ", ".join(info["rewritten"]) or "no file"))
    if info["note"]:
        print("   WARN  %s - those references will not resolve in the uploaded copy." % info["note"])
    if info["missing"]:
        print("   FAIL  the bundle references shared files it does not carry:")
        for m in info["missing"]:
            print("         - %s" % m)
        return False

    if check_only:
        print("   OK    validation passed (%d files would be bundled)" % len(members))
        return True

    out_path = os.path.abspath(out_path or (name + ".skill"))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, data in members:
            z.writestr("%s/%s" % (name, rel), data)

    # re-validate from inside the zip: check what the uploader actually reads
    with zipfile.ZipFile(out_path) as z:
        member = "%s/SKILL.md" % name
        if member not in z.namelist():
            os.remove(out_path)
            print("   FAIL  built bundle has no %s (deleted)" % member)
            return False
        problems = validate(z.read(member).decode("utf-8"))
    if problems:
        os.remove(out_path)
        print("   FAIL  post-build validation failed, bundle deleted: %s" % "; ".join(problems))
        return False

    print("   OK    %s  (%d files, %.1f KB, verified from inside the zip)"
          % (out_path, len(members), os.path.getsize(out_path) / 1024.0))
    return True


def main():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill-dir", action="append", default=None,
                    help="skill folder to package; repeatable. Defaults to this script's skill.")
    ap.add_argument("--out", help="output path (only valid with a single --skill-dir)")
    ap.add_argument("--check", action="store_true", help="validate only, write nothing")
    ap.add_argument("--no-shared", action="store_true",
                    help="do not embed the sibling _shared folder (references to it will not resolve)")
    args = ap.parse_args()
    global NO_SHARED
    NO_SHARED = args.no_shared

    dirs = args.skill_dir or [here]
    if args.out and len(dirs) > 1:
        sys.exit("--out cannot be combined with multiple --skill-dir values")

    results = [package(d, args.out, args.check) for d in dirs]
    ok, bad = sum(results), len(results) - sum(results)
    print()
    print("%d succeeded, %d failed" % (ok, bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
