"""Prepare worker constraints and verify the actual checkout against a bound attempt."""

import argparse
import csv
import fnmatch
from functools import cache
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


TASK = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
RESERVED = (".git/**", ".orchestration/**", ".claude/**", ".agents/**", ".codex/**",
            ".github/**", "docs/context/**", "docs/project/**", "RUNLOG.md",
            "**/AGENTS.md", "**/CLAUDE.md", "**/.gitignore", "**/.gitattributes")
# The schema pins this closed set. No expression, module or command comes from the brief.
CHECKS = {"diff.inspect": None, "stock.preview": "sample-v1", "inputs.unchanged": None}
STATUSES = ("FAIL", "REVIEW_REQUIRED", "INCOMPLETE", "PASS")


def _json(raw):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate JSON key")
        return result
    result = json.loads(raw, object_pairs_hook=unique, parse_constant=int)
    if not isinstance(result, dict):
        raise ValueError("expected a JSON object")
    return result


def allowed(path, patterns):
    """Match Git paths by segment, with ** consuming zero or more segments."""
    parts = path.split("/")
    for pattern in patterns:
        tokens = pattern.split("/")

        @cache
        def matches(i, j):
            if j == len(tokens):
                return i == len(parts)
            if tokens[j] == "**":
                return matches(i, j + 1) or (i < len(parts) and matches(i + 1, j))
            return (i < len(parts) and fnmatch.fnmatchcase(parts[i], tokens[j])
                    and matches(i + 1, j + 1))

        if matches(0, 0):
            return True
    return False


def _writable(path, spec):
    protected = (*RESERVED, *spec["protect"])
    return allowed(path, spec["write"]) and not allowed(
        path.casefold(), (p.casefold() for p in protected))


def _paths(items, literal=False):
    if not isinstance(items, list):
        raise ValueError("expected an array of paths")
    seen = set()
    for item in items:
        if (not isinstance(item, str) or any(c in item for c in "\\:?[]<>\"|")
                or not item.isprintable() or (literal and "*" in item)
                or item.casefold() in seen):
            raise ValueError("invalid or repeated path")
        seen.add(item.casefold())
        for part in item.split("/"):
            if not part or part.endswith((".", " ")) or ("**" in part and part != "**"):
                raise ValueError("expected normalized project-relative paths")


def parse_brief(content, task=None):
    """Use this parser for both dispatch and acceptance."""
    if isinstance(content, bytes):
        content = content.decode("utf-8")
    fences = re.findall(r"(?m)^[ \t]*(?:`{3,}|~{3,})[ \t]*json\b", content, re.I)
    block = re.search(r"(?ms)^```json[ \t]*\r?\n(.*?)^```[ \t]*\r?$", content)
    if len(fences) != 1 or not block:
        raise ValueError("one fenced json constraint block required")
    spec = _json(block[1])
    fields = {"schema", "task", "write", "protect", "checks"}
    if not fields <= spec.keys() <= fields | {"requiredOutputs"}:
        raise ValueError("missing or unknown constraint field")
    if type(spec["schema"]) is not int or spec["schema"] != 1:
        raise ValueError("unsupported brief schema")
    if (not isinstance(spec["task"], str) or not TASK.fullmatch(spec["task"])
            or (task is not None and task != spec["task"])):
        raise ValueError("invalid or mismatched task")
    _paths(spec["write"])
    _paths(spec["protect"])
    if any("*" not in p and not _writable(p, spec) for p in spec["write"]):
        raise ValueError("explicit write conflicts with a protected path")
    required = spec.get("requiredOutputs", [])
    _paths(required, literal=True)
    if any(not _writable(path, spec) for path in required):
        raise ValueError("required outputs must be inside the permitted scope")
    if not isinstance(spec["checks"], list) or not spec["checks"]:
        raise ValueError("at least one check is required")
    seen = set()
    for check in spec["checks"]:
        if not isinstance(check, dict) or not isinstance(check.get("id"), str):
            raise ValueError("expected a check ID")
        key = check["id"]
        expected = {"id": key}
        if CHECKS.get(key):
            expected["fixture"] = CHECKS[key]
        if key not in CHECKS or key in seen or check != expected:
            raise ValueError("unknown, repeated or malformed check")
        seen.add(key)
    if seen == {"inputs.unchanged"}:
        raise ValueError("an input integrity check alone cannot verify an outcome")
    if "inputs.unchanged" in seen and not spec["protect"]:
        raise ValueError("inputs.unchanged needs protected input paths")
    if "stock.preview" in seen and len(required) != 1:
        raise ValueError("stock.preview needs one explicit output")
    if "stock.preview" in seen and ("inputs.unchanged" not in seen or not all(
            allowed(name, spec["protect"]) for name in ("fixtures/stock.csv", "fixtures/incoming.csv"))):
        raise ValueError("stock.preview needs both fixtures protected and checked")
    return spec


def fingerprint(state):
    data = json.dumps(state, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def _git(folder, *args):
    proc = subprocess.run(["git", "--no-optional-locks", "-C", str(folder), *args],
                          capture_output=True, timeout=60, stdin=subprocess.DEVNULL)
    if proc.returncode:
        raise ValueError(f"cannot establish checkout state ({args[0]})")
    return proc.stdout


def snapshot(folder):
    """Fingerprint actual bytes, including existing local edits and both sides of moves."""
    folder = folder.resolve(strict=True)
    if Path(os.fsdecode(_git(folder, "rev-parse", "--show-toplevel").rstrip(b"\n"))).resolve() != folder:
        raise ValueError("run from the Git worktree root")
    head = _git(folder, "rev-parse", "--verify", "HEAD").decode().strip()
    branch = os.fsdecode(_git(folder, "rev-parse", "--abbrev-ref", "HEAD").rstrip(b"\n"))
    index = _git(folder, "ls-files", "--stage", "-z")
    names = _git(folder, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    files = {}
    for raw in names.split(b"\0"):
        if not raw or raw == b"RUNLOG.md" or raw.startswith(b".orchestration/logs/"):
            continue
        name = os.fsdecode(raw)
        path = folder / name
        if path.parent.resolve() != path.parent:
            raise ValueError("cannot verify redirected path")
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError:
            continue  # tracked, deleted in this worktree
        if not stat.S_ISREG(mode):
            raise ValueError(f"unsupported link or special file: {name}")
        with path.open("rb") as stream:
            files[name] = f"{mode:o}:" + hashlib.file_digest(stream, "sha256").hexdigest()
    return {"head": head, "branch": branch, "index": hashlib.sha256(index).hexdigest(),
            "files": files}


def _stock(folder, seen):
    """The lead records visible label/value pairs, independently of the implementation."""
    def read(name):
        path = folder / "fixtures" / name
        if path.resolve() != path:
            raise ValueError("redirected fixture")
        with path.open(encoding="utf-8", newline="") as stream:
            rows = csv.reader(stream, strict=True)
            if next(rows, None) != ["sku", "qty"]:
                raise ValueError("unexpected columns")
            data = {}
            for sku, qty in rows:
                if sku in data:
                    raise ValueError("duplicate SKU")
                data[sku] = int(qty)
        return data
    try:
        stock, incoming = read("stock.csv"), read("incoming.csv")
    except (csv.Error, ValueError, OSError):
        return "REVIEW_REQUIRED", "ambiguous or inaccessible sample input"
    if stock != {"A1": 7, "B2": 4} or incoming != {"A1": 2, "C3": 5}:
        return "REVIEW_REQUIRED", "sample-v1 is stale"
    if not isinstance(seen, dict):
        return "INCOMPLETE", "inspect visible labels and omitted B2"
    expected = {"Replace": incoming["A1"], "Add": stock["A1"] + incoming["A1"],
                "Preserve": stock["A1"], "B2": stock["B2"]}
    if seen != expected or any(type(n) is not int for n in seen.values()):
        return "FAIL", "displayed quantities disagree with inputs"
    return "PASS", "displayed quantities agree with both files"


def _check(key, folder, spec, baseline, current, record):
    if key == "inputs.unchanged":
        paths = [p for p in baseline["files"] if allowed(p, spec["protect"])]
        if not paths:
            return "INCOMPLETE", "zero protected inputs observed"
        if any(baseline["files"][p] != current["files"].get(p) for p in paths):
            return "FAIL", "protected inputs changed"
        return "PASS", f"compared {len(paths)} protected file(s)"
    if key == "stock.preview":
        status, reason = _stock(folder, record.get("visible"))
        if status != "PASS":
            return status, reason
    note = record.get("observation")
    if record.get("status") not in STATUSES or not isinstance(note, str) or not note.strip():
        return "INCOMPLETE", "direct inspection required"
    if "exit" in record or "cases" in record:
        if type(record.get("exit")) is not int or type(record.get("cases")) is not int:
            return "INCOMPLETE", "supply the original exit code and relevant case count"
        if record["cases"] <= 0:
            return "INCOMPLETE", "zero relevant cases"
        if record["exit"] and record["status"] == "PASS":
            return "INCOMPLETE", "nonzero exit contradicts a passing result"
    return record["status"], note


def evaluate(folder, brief, baseline, *, evidence=None):
    """Return scoped verification evidence. This result cannot release a launch or merge."""
    folder = folder.resolve()
    spec = parse_brief(brief)
    current = snapshot(folder)
    if not isinstance(baseline, dict) or baseline.keys() != current.keys() or not isinstance(
            baseline["files"], dict):
        raise ValueError("invalid baseline")
    before, after = baseline["files"], current["files"]
    changed = sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p))
    candidate = fingerprint(current)
    checks = []

    def add(key, status, note):
        checks.append({"id": key, "status": status, "observation": note})

    if any(current[k] != baseline[k] for k in ("head", "branch", "index")):
        add("git", "FAIL", "worker changed Git HEAD, branch or index")
    outside = [p for p in changed if not _writable(p, spec)]
    if outside:
        add("scope", "FAIL", "outside writable scope: " + ", ".join(outside))
    missing = [p for p in spec.get("requiredOutputs", []) if p not in after]
    if missing:
        add("outputs", "FAIL", "missing: " + ", ".join(missing))
    records = {}
    inspector = None
    if evidence is not None:
        if (not isinstance(evidence, dict) or evidence.get("task") != spec["task"]
                or evidence.get("candidate") != candidate
                or not isinstance(evidence.get("checks"), dict)
                or not evidence["checks"].keys() <= {item["id"] for item in spec["checks"]}
                or not isinstance(evidence.get("inspector"), str) or not evidence["inspector"].strip()):
            add("inspection", "INCOMPLETE", "missing or stale inspection binding")
        else:
            records, inspector = evidence["checks"], evidence["inspector"]
    for item in spec["checks"]:
        key = item["id"]
        record = records.get(key, {})
        status, note = _check(key, folder, spec, baseline, current,
                              record if isinstance(record, dict) else {})
        add(key, status, note)
        if isinstance(record, dict) and key != "inputs.unchanged":
            for field in ("exit", "cases"):
                if type(record.get(field)) is int:
                    checks[-1][field] = record[field]
    if snapshot(folder) != current:
        add("verification", "FAIL", "candidate changed during verification")
    return {"task": spec["task"], "candidate": candidate, "changed": changed,
            "status": min((c["status"] for c in checks), key=STATUSES.index),
            "checks": checks, "inspector": inspector}


def verify_attempt(folder, task, attempt, inspection):
    if __package__:
        from .approval import completed, verify_binding
    else:
        from approval import completed, verify_binding

    if not TASK.fullmatch(task) or attempt < 1:
        raise ValueError("invalid task or attempt")
    root = folder.resolve()
    logs = root / ".orchestration" / "logs" / task / f"attempt-{attempt:03d}"
    if logs.resolve() != logs:
        raise ValueError("redirected attempt")
    binding = _json((logs / "binding.json").read_bytes())
    brief = (logs / "brief.md").read_bytes()
    baseline = _json((logs / "baseline.json").read_bytes())
    digest = hashlib.sha256(brief).hexdigest()
    expected = {"task": task, "attempt": attempt, "worktree": str(root),
                "baseline": fingerprint(baseline), "brief_sha256": digest}
    if any(binding.get(k) != v for k, v in expected.items()):
        raise ValueError("attempt binding does not match supplied evidence")
    verify_binding(root, binding)
    handoff = completed(root, binding)
    parse_brief(brief, task)
    evidence = None
    if inspection:
        if inspection.resolve().is_relative_to(root):
            raise ValueError("keep inspection evidence outside worker write access")
        evidence = _json(inspection.read_bytes())
        if evidence.get("attempt") != attempt or evidence.get("brief_sha256") != digest:
            raise ValueError("inspection belongs to another assignment")
    result = evaluate(root, brief, baseline, evidence=evidence)
    verify_binding(root, binding)
    if result["candidate"] != handoff.get("candidate"):
        raise ValueError("candidate changed after handoff")
    return {**result, "attempt": attempt, "brief_sha256": digest}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("-C", type=Path, default=Path.cwd(), dest="root")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("snapshot")
    prepare = commands.add_parser("prepare", allow_abbrev=False)
    prepare.add_argument("task")
    for flag in ("write", "protect", "output"):
        prepare.add_argument("--" + flag, action="append", default=[])
    prepare.add_argument("--check", choices=CHECKS, action="append")
    verify = commands.add_parser("verify")
    verify.add_argument("task")
    verify.add_argument("attempt", type=int)
    verify.add_argument("--inspection", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "snapshot":
            print(fingerprint(snapshot(args.root)))
            return 0
        if args.command == "prepare":
            checks = [{"id": key, **({"fixture": CHECKS[key]} if CHECKS[key] else {})}
                      for key in (args.check or ["diff.inspect"])]
            spec = {"schema": 1, "task": args.task, "write": args.write,
                    "protect": args.protect, "checks": checks}
            if args.output:
                spec["requiredOutputs"] = args.output
            block = "```json\n" + json.dumps(spec, indent=2) + "\n```"
            parse_brief(block)
            print(block)
            return 0
        result = verify_attempt(args.root, args.task, args.attempt, args.inspection)
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
        result = {"status": "REVIEW_REQUIRED", "reason": str(exc)}
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.dont_write_bytecode = True  # Sibling imports must not alter the candidate.
    raise SystemExit(main())
