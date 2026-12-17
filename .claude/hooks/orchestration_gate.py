"""Claude PreToolUse precheck. The launcher repeats validation before effects."""
import json
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
# A hook failure must not turn every unrelated shell command into a failed dispatch.
HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent / "tools" if HERE.name == "hooks" else HERE
CODEX = r"""(?:^|[\s;&|("'/$\\])codex(?:\.(?:exe|cmd|ps1))?["']?\s+"""
EXEC = re.compile(CODEX + r"(?:[^;&|\n]*\s)?(?:exec|e)\b", re.I)
HELP = re.compile(r"^\s*(?:&\s*)?(?:codex(?:\.exe)?)\s+(?:exec|e)\s+(?:--help|-h)\s*$", re.I)
WRAPPER = re.compile(r"""(?:^|[\s;&|("'/$\\])(?:python(?:\d(?:\.\d+)?)?|py)(?:\.exe)?["']?\s+[^;&|\n]*?run_worker\.py\b["']?""", re.I)
ARGS = re.compile(r"\s+--task\s+([a-zA-Z0-9_.-]+)\s+--attempt\s+([0-9]+)\s*")


def decide(command, root):
    if EXEC.search(command) and not HELP.fullmatch(command):
        return "Use .claude/tools/run_worker.py with a released preflight."
    match = WRAPPER.search(command)
    if not match:
        return None
    tail = command[match.end():]
    if tail.strip() in {"-h", "--help"}:
        return None
    args = ARGS.fullmatch(tail)
    if not args:
        return "Run one wrapper command with --task ID --attempt N."
    try:
        sys.path.insert(0, str(TOOLS))
        import approval
        approval.preflight(root.resolve(), args[1], int(args[2]))
    except Exception as exc:  # malformed or unavailable dispatch inputs fail closed
        return "Dispatch preflight unavailable: " + str(exc)
    return None


def main():
    try:
        event = json.load(sys.stdin)
        command = event["tool_input"]["command"]
        if not isinstance(command, str) or not command.strip():
            raise ValueError("expected a shell command")
        root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or Path.cwd())
        reason = decide(command, root)
    except (ValueError, TypeError, KeyError, OSError):
        reason = "Cannot verify this shell request. Check the hook input."
    if reason:
        print("Blocked by orchestration gate:", reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
