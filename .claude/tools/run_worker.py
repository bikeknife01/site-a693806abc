"""Reserve and dispatch one verified attempt. See docs/dispatch.md."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import approval
from approval import digest, parse, require
import task_gate


def pinned(root, profile, key):
    path = Path(profile[key])
    require(path.is_absolute() and path.resolve() == path and not path.is_relative_to(root)
            and path.is_file(), f"need an external absolute {key} path")
    require(digest(path.read_bytes()) == profile[key + "_sha256"], f"{key} identity changed")
    return path


def probe(executable, *args):
    proc = subprocess.run([str(executable), *args], stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=30, cwd=executable.parent)
    require(proc.returncode == 0, f"failed capability check: {args[0]}")
    return proc.stdout + proc.stderr if args[0] == "login" else proc.stdout


def resolve(root, profile, role):
    """Match observed capability evidence to the reviewed executable and role table."""
    codex = pinned(root, profile, "codex")
    require(os.name != "nt" or codex.suffix.lower() == ".exe", "select the packaged executable")
    roles = parse(pinned(root, profile, "roles").read_bytes())["roles"]
    options = approval.unique((r["role"], r) for r in roles if r["client"] == "Codex")
    version = re.search(rb"(\d+)\.(\d+)\.(\d+)", probe(codex, "--version"))
    require(version and tuple(map(int, version.groups())) >= (0, 177, 0),
            "need supported Codex version")
    require(re.search(rb"(?im)^logged in using chatgpt\b", probe(codex, "login", "status")),
            "need active subscription login")
    require(b"--ignore-user-config" in probe(codex, "exec", "--help"),
            "need Codex with --ignore-user-config")
    models = parse(probe(codex, "debug", "models", "--bundled"))["models"]
    listed = {(item["slug"], mode["effort"]) for item in models
              for mode in item.get("supported_reasoning_levels", [])}
    eligible = approval.sequence(profile["eligible_roles"], "qualified roles")
    seen = set()
    while role in approval.ROLES and role not in seen:
        seen.add(role)
        row = options[role]
        if role in eligible and (row["model"], row["effort"]) in listed:
            return codex, row
        role = row["fallback"]
    raise ValueError("no qualified subscription fallback, ask Andy")


def record(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, sort_keys=True)
        handle.write("\n")


def prior(claim, binding):
    ident = claim / "binding"
    require(ident.is_file(), "uncertain reservation, reconcile before retrying")
    require(ident.read_text() == task_gate.fingerprint(binding), "attempt already bound differently")
    done = claim / "completed.json"
    if not done.exists():
        raise ValueError("already reserved, active or interrupted; reconcile before retrying")
    print("Already dispatched. Original handoff only:", done.read_text().strip())
    return 0 if parse(done.read_bytes())["exit"] == 0 else 1


def spawn(root, codex, role, brief, sandbox):
    # Codex reads the verified bytes through stdin, never a subsequent checkout read.
    with tempfile.TemporaryDirectory(prefix="dispatch-") as folder:
        result = Path(folder) / "result.md"
        command = [str(codex), "-a", "never", "exec", "--ephemeral", "--ignore-user-config", "--sandbox", sandbox,
                   "-m", role["model"], "-c", "model_reasoning_effort=" + json.dumps(role["effort"]),
                   "--output-last-message", str(result), "-"]
        env = {k: v for k, v in os.environ.items() if k.upper() not in
               {"OPENAI_API_KEY", "CODEX_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"}}
        proc = subprocess.run(command, cwd=root, env=env, input=brief, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL)
        message = result.read_bytes() if result.is_file() and not result.is_symlink() else b""
        return proc.returncode or (0 if message.strip() else 1), message


def retry_budget(previous, decision, role):
    """Advance only on a coordinator-confirmed defect. Never infer cause from exit code."""
    counts = dict(previous["defects"])
    kind = decision["kind"]
    require(kind in ("defect", "environment", "changed-goal", "experiment", "review"),
            "unknown prior disposition")
    approval.present(decision["evidence"], "prior disposition evidence")
    approval.present(decision["approach"], "next approach and check")
    if kind == "defect":
        prior_role = previous["role"]
        require(prior_role in counts, "reviews do not count as implementation defects")
        counts[prior_role] += 1
    require((role == "reviewer-codex") == (previous["role"] == "reviewer-codex"),
            "do not relabel a worker task as a review")
    if role == "reviewer-codex":
        require(kind in ("environment", "review"), "need renewed review evidence")
        return counts
    tiers = approval.ROLES[:3]
    if counts["implementer-hard"] >= 2:
        require(role == "implementer-hard" and decision.get("actor") == "Andy",
                "hard attempts exhausted, await Andy's decision")
        approval.present(decision.get("diagnosis"), "single diagnosis or unavailability")
        approval.present(decision.get("release"), "owner decision for this attempt")
    for index, tier in enumerate(tiers[:2]):
        require(counts[tier] < 3 or tiers.index(role) > index,
                f"{tier} exhausted, escalate")
    return counts


def history(claim, attempt, role):
    if attempt == 1:
        return dict.fromkeys(approval.ROLES[:3], 0)
    last = claim.parent / f"attempt-{attempt-1:03d}"
    finished = last / "completed.json"
    if not finished.exists():
        finished = last / "reconciled.json"
    require(finished.is_file(), "missing or uncertain previous attempt")
    previous = parse(finished.read_bytes())
    # Dispositions are coordinator-owned. The previous result is immutable.
    decision = parse((last / "disposition.json").read_bytes())
    require(decision["binding"] == previous["binding"], "mismatched prior disposition")
    return retry_budget(previous, decision, role)


def run(root, task, attempt):
    binding = approval.entry(root, approval.identifier(task), attempt)
    claim = approval.reservation(root, binding)
    require(claim.resolve() == claim, "redirected reservation")
    if claim.exists():
        return prior(claim, binding)
    binding, baseline, brief, profile = approval.preflight(root, task, attempt)
    codex, role = resolve(root, profile, binding["role"])
    review = binding["role"] == "reviewer-codex"
    sandbox = "read-only" if review else "workspace-write"
    require(review == (role["role"] == "reviewer-codex"), "unsafe fallback")
    if role["role"] != binding["role"]:
        print("Using approved fallback:", role["role"], file=sys.stderr)

    # Git's common directory supplies one identity across worktrees and mounts.
    # A crashed writer leaves its lease for the coordinator to reconcile.
    common = claim.parent.parent
    require(common.resolve() == common and claim.resolve() == claim, "redirected reservation")
    defects = history(claim, attempt, role["role"])
    name = f"attempt-{attempt:03d}"
    evidence = root / ".orchestration" / "logs" / task / name
    require(evidence.resolve() == evidence, "redirected evidence")
    common.mkdir(mode=0o700, exist_ok=True)
    tree = Path(os.fsdecode(task_gate._git(root, "rev-parse", "--absolute-git-dir").strip()))
    lease = tree / "home-repo-active"
    require(not lease.exists(), "active or uncertain worktree, reconcile before reuse")
    record(lease, {"task": task, "attempt": attempt})
    try:
        if claim.exists():
            return prior(claim, binding)
        require(not evidence.exists(), "existing evidence, reconcile before reusing attempt")
        try:
            claim.mkdir(parents=True, mode=0o700)
        except FileExistsError:
            return prior(claim, binding)
        identity = task_gate.fingerprint(binding)
        (claim / "binding").write_text(identity, encoding="ascii")
        evidence.mkdir(mode=0o700, parents=True)
        ignore = evidence.parent.parent / ".gitignore"
        if not ignore.exists():
            with ignore.open("x", encoding="ascii") as f:
                f.write("*\n")
        record(evidence / "binding.json", binding)
        record(evidence / "baseline.json", baseline)
        (evidence / "brief.md").write_bytes(brief)
        original_log = approval.project_file(root, "RUNLOG.md")
        require(approval.preflight(root, task, attempt) == (binding, baseline, brief, profile),
                "launch inputs changed")
        require(approval.project_file(root, evidence / "brief.md") == brief, "snapshot changed")
        require(history(claim, attempt, role["role"]) == defects, "prior disposition changed")
        start = time.time()
        details = {"binding": identity, "defects": defects, "role": role["role"], "model": role["model"],
                   "effort": role["effort"], "sandbox": sandbox, "started": start}
        record(claim / "started.json", details)
        require(pinned(root, profile, "codex") == codex, "changed executable")
        code, result = spawn(root, codex, role, brief, sandbox)
        require(approval.project_file(root, evidence / "brief.md") == brief and
                parse(approval.project_file(root, evidence / "binding.json")) == binding and
                parse(approval.project_file(root, evidence / "baseline.json")) == baseline,
                "protected attempt evidence changed")
        with (evidence / "result.md").open("xb") as f:
            f.write(result)
        require(approval.project_file(root, "RUNLOG.md") == original_log, "RUNLOG changed")
        approval.verify_binding(root, binding)
        report = task_gate.evaluate(root, brief, baseline)
        record(evidence / "checks.json", report)
        ok = code == 0 and report["status"] not in {"FAIL", "REVIEW_REQUIRED"}
        details.update(exit=code or (0 if ok else 1), candidate=report["candidate"],
                       check_status=report["status"], finished=time.time())
        record(evidence / "execution.log", details)
        record(claim / "completed.json", details)
        print("Worker returned. Verification and review remain separate.", evidence,
              report["status"], file=sys.stderr)
        print(result.decode("utf-8", errors="replace")[:6000])
        return 0 if ok else 1
    finally:
        # No automatic recovery after an uncertain start.
        if not claim.exists() or (claim / "completed.json").exists():
            lease.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--task", required=True)
    parser.add_argument("--attempt", type=int, required=True)
    args = parser.parse_args()
    try:
        require(args.attempt > 0, "invalid attempt")
        return run(approval.project_root(), args.task, args.attempt)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print("Dispatch held:", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
