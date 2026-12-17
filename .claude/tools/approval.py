"""Shared dispatch preflight. Receipts live outside the project. See docs/dispatch.md."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

sys.dont_write_bytecode = True
# Source and installed callers load the sibling file, even from another cwd.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_gate

PLAN = Path(".orchestration/PLAN.md")
ROLES = ("implementer-simple", "implementer-routine", "implementer-hard", "reviewer-codex")
REVIEWS = {"plan-critic", "reviewer-codex", "milestone-reviewer"}
STORE = Path.home() / ".home-repo" / "dispatch"
BLOCK = re.compile(r"^```json[ \t]*\r?\n(.*?)^```[ \t]*\r?$", re.M | re.S)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, f"duplicate key {key!r}")
        out[key] = value
    return out


def parse(data):
    return json.loads(data, object_pairs_hook=unique, parse_constant=lambda k: int(k))


def fields(obj, names):
    require(isinstance(obj, dict) and set(obj) == set(names.split()), f"expected fields: {names}")


def present(value, label):
    require(isinstance(value, str) and value.strip().casefold() not in
            {"", "...", "?", "-", "tbd", "none", "null", "todo", "pending", "n/a", "unknown"}
            and not re.fullmatch(r"<.*>", value.strip()), f"missing {label}")
    return value


def identifier(key):
    require(isinstance(key, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}", key)
            and not key.endswith(".") and not re.fullmatch(
                r"(?i)(con|aux|prn|nul|com[1-9]|lpt[1-9])(\..*)?", key), "invalid identifier")
    return key


def sequence(values, label):
    require(isinstance(values, list) and all(isinstance(i, str) for i in values)
            and len(set(values)) == len(values), f"invalid or duplicate {label}")
    return set(values)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def project_file(root, path):
    p = root / path
    require(p.resolve() == p and p.is_file(), f"missing or redirected {path}")
    return p.read_bytes()


def approvals(text, task, head, reviews):
    """Resolve only the assigned task. Reject malformed plan-wide data."""
    sections = re.split(r"(?m)^## Approval[ \t]*\r?$", text)
    require(len(sections) == 2, "need one ## Approval")
    section = re.split(r"(?m)^## ", sections[1])[0].strip()
    match = BLOCK.fullmatch(section)
    require(match and len(BLOCK.findall(section)) == 1, "need one JSON approval block")
    plan = parse(match[1])
    fields(plan, "revision base tasks consequential critic questions no_questions_reason")
    present(plan["revision"], "revision")
    require(plan["base"] == head and head, "plan base differs from HEAD")
    tasks = sequence(plan["tasks"], "tasks")
    for name in tasks:
        identifier(name)
    require(task in tasks, "assignment absent from plan")
    require(type(plan["consequential"]) is bool, "missing consequence classification")
    require(not plan["consequential"] or reviews == REVIEWS, "consequential plan needs full review")
    qs = plan["questions"]
    require(isinstance(qs, list), "expected questions")
    if qs:
        require(plan["no_questions_reason"] is None, "conflicting no-choice reason")
    else:
        present(plan["no_questions_reason"], "reason for no questions")
    seen = set()
    for q in qs:
        fields(q, "id tasks scope question options recommendation answer")
        qid = identifier(present(q["id"], "question id"))
        require(qid.casefold() not in seen, "duplicate question")
        seen.add(qid.casefold())
        affected = sequence(q["tasks"], "affected tasks")
        require(affected and affected <= tasks, f"{qid} has unknown or missing tasks")
        for key in ("scope", "question", "recommendation"):
            present(q[key], key)
        options = q["options"]
        require(isinstance(options, dict) and len(options) >= 2, "missing options")
        for key, meaning in options.items():
            present(key, "option")
            present(meaning, "meaning")
        answer = q["answer"]
        if answer is None:
            require(task not in affected, f"{qid} awaits a decision")
            continue
        fields(answer, "reply meaning evidence scope")
        for key in answer:
            present(answer[key], key)
        require(answer["scope"] == q["scope"], "decision scope changed")
        reply = answer["reply"].strip()
        if reply in options:
            require(answer["meaning"] == options[reply], "reply no longer matches option")
        else:
            require(len(reply) > 1, "unknown option")

    critic = plan["critic"]
    fields(critic, "verdict evidence findings release")
    verdict = critic["verdict"]
    require(isinstance(critic["findings"], list), "invalid findings")
    if verdict is None:
        require("plan-critic" not in reviews and not critic["findings"] and
                critic["release"] is None and critic["evidence"] is None, "missing plan critique")
    else:
        require("plan-critic" in reviews and verdict in ("ready", "revise"), "unresolved critique")
        present(critic["evidence"], "critique evidence")
        holds = []
        for finding in critic["findings"]:
            fields(finding, "tasks severity evidence")
            scope = sequence(finding["tasks"], "finding tasks")
            require(scope <= tasks and finding["severity"] in ("routine", "material"),
                    "invalid critic scope or severity")
            present(finding["evidence"], "finding evidence")
            if not scope or task in scope:
                holds.append(finding["severity"])
        if verdict == "revise" and not critic["findings"]:
            holds.append("material")
        release = critic["release"]
        if holds or release is not None:
            fields(release, "revision actor tasks evidence resolution")
            scope = sequence(release["tasks"], "release tasks")
            require(scope and scope <= tasks and release["revision"] == plan["revision"],
                    "invalid release scope or revision")
            present(release["evidence"], "release evidence")
            present(release["resolution"], "resolution")
            require(release["actor"] in ("Claude", "Andy"), "invalid release actor")
            if holds:
                require(task in scope and (release["actor"] == "Andy" or "material" not in holds),
                        "affected decision needs release from the responsible owner")
    return plan["revision"]


def assignment(root, task, attempt, role, authority, reason, reviews, milestone, baseline):
    identifier(task)
    identifier(authority)
    require(type(attempt) is int and 0 < attempt < 1000000, "invalid attempt")
    require(role in ROLES and sequence(reviews, "reviews") <= REVIEWS, "unknown role or review")
    require(len(reviews) == 3 or present(reason, "review omission reason"), "missing rationale")
    path = root / PLAN
    revision = plan_hash = None
    if path.exists() or path.is_symlink():
        raw = project_file(root, PLAN)
        plan_hash = digest(raw)
        if milestone:
            revision = approvals(raw.decode(), task, baseline["head"], set(reviews))
        else:
            # A named plan dependency cannot silently become a standalone job.
            require(not re.search(r'(?m)"' + re.escape(task) + r'"', raw.decode()),
                    "task referenced by plan, use milestone preflight")
    else:
        require(not milestone, "missing required milestone plan")
    require(milestone or "plan-critic" not in reviews, "plan review requires a plan")
    brief = project_file(root, Path(".orchestration/briefs") / (task + ".md"))
    contract = task_gate.parse_brief(brief, task)
    require(role != "reviewer-codex" or not contract["write"], "reviewers cannot write")
    return {"task": task, "attempt": attempt, "mode": "milestone" if milestone else "brief",
            "plan_revision": revision, "plan_sha256": plan_hash, "brief_sha256": digest(brief),
            "baseline": task_gate.fingerprint(baseline), "worktree": str(root), "role": role,
            "environment": sys.platform, "authority": authority,
            "reviews": {"required": sorted(reviews), "reason": reason}}, brief


def entry(root, task, attempt):
    items = [parse(x) for x in BLOCK.findall(project_file(root, "RUNLOG.md").decode())]
    matches = [v for v in items if isinstance(v, dict) and v.get("task") == task
               and v.get("attempt") == attempt]
    require(len(matches) == 1, "need one RUNLOG entry matching task and attempt")
    return matches[0]


def profile(root, authority):
    path = STORE / (identifier(authority) + ".json")
    require(path.resolve() == path and not path.is_relative_to(root), "invalid authority location")
    raw = path.read_bytes()
    record = parse(raw)
    require(record["worktree"] == str(root) and record["environment"] == sys.platform,
            "delegation or verified environment does not match")
    require(type(record["expires"]) is int and record["expires"] > time.time(),
            "expired capability evidence")
    for field in ("delegation", "capabilities", "scope"):
        present(record[field], field)
    return record, digest(raw)


def release_key(binding, authority_digest):
    return task_gate.fingerprint({"binding": binding, "profile": authority_digest})


def verify_binding(root, binding):
    task, attempt = identifier(binding["task"]), binding["attempt"]
    require(binding == entry(root, task, attempt) and binding["worktree"] == str(root),
            "assignment changed")
    record, identity = profile(root, binding["authority"])
    receipt = STORE / (release_key(binding, identity) + ".release")
    require(receipt.is_file() and receipt.resolve() == receipt, "missing independent dispatch release")
    present(receipt.read_text(encoding="utf8"), "release evidence")
    brief = project_file(root, f".orchestration/briefs/{task}.md")
    require(digest(brief) == binding["brief_sha256"], "brief changed")
    plan = root / PLAN
    current = digest(project_file(root, PLAN)) if plan.exists() or plan.is_symlink() else None
    require(current == binding["plan_sha256"], "plan changed")
    return record


def preflight(root, task, attempt):
    binding = entry(root, identifier(task), attempt)
    record = verify_binding(root, binding)
    baseline = task_gate.snapshot(root)
    expected, brief = assignment(root, task, attempt, binding["role"], binding["authority"],
                                 binding["reviews"]["reason"], binding["reviews"]["required"],
                                 binding["mode"] == "milestone", baseline)
    require(expected == binding, "stale baseline or assignment")
    return binding, baseline, brief, record


def common(root):
    raw = task_gate._git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(os.fsdecode(raw.rstrip(b"\n"))).resolve() / "home-repo-dispatch"


def reservation(root, binding):
    return common(root) / identifier(binding["task"]).lower() / f"attempt-{binding['attempt']:03d}"


def completed(root, binding):
    path = reservation(root, binding)
    require(path.is_dir() and (path / "completed.json").is_file(), "worker pending or interrupted")
    done = parse((path / "completed.json").read_bytes())
    require(done["binding"] == task_gate.fingerprint(binding) and done["exit"] == 0,
            "failed worker or mismatched completion")
    return done


def project_root():
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()).resolve()


def profile_template(codex, roles):
    # Discovery is local only. The printed scaffold cannot release work.
    out = {"worktree": str(project_root()), "environment": sys.platform,
           "expires": 0, "delegation": None, "scope": None, "capabilities": None,
           "eligible_roles": []}
    for key, value in (("codex", codex), ("roles", roles)):
        path = Path(value).resolve(strict=True)
        out[key] = str(path)
        out[key + "_sha256"] = digest(path.read_bytes())
    print(json.dumps(out, indent=2))


def main():
    if sys.argv[1:2] == ["--profile-template"]:
        require(len(sys.argv) == 4, "use --profile-template CODEX_EXECUTABLE MODEL_ROLES_JSON")
        return profile_template(*sys.argv[2:])
    parser = argparse.ArgumentParser(description="Preview a preflight binding. Does not authorize execution.")
    parser.add_argument("--task", required=True)
    parser.add_argument("--attempt", type=int)
    parser.add_argument("--check-plan", action="store_true")
    parser.add_argument("--role", choices=ROLES)
    parser.add_argument("--authority")
    parser.add_argument("--milestone", action="store_true")
    parser.add_argument("--review", action="append", choices=sorted(REVIEWS), default=[])
    parser.add_argument("--reason", default="")
    args = parser.parse_args()
    root = project_root()
    if args.check_plan:
        raw = project_file(root, PLAN)
        print("Plan structure and cited decisions checked:", approvals(raw.decode(), args.task,
              task_gate.snapshot(root)["head"], sequence(args.review, "reviews")))
        return
    require(args.role and args.authority and args.attempt, "need --role, --authority, --attempt")
    binding, _ = assignment(root, args.task, args.attempt, args.role, args.authority,
                            args.reason, args.review, args.milestone, task_gate.snapshot(root))
    print("```json\n" + json.dumps(binding, indent=2) + "\n```")
    _, identity = profile(root, args.authority)
    print("Coordinator receipt:", STORE / (release_key(binding, identity) + ".release"), file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.exit(f"Cannot bind assignment: {exc}")
