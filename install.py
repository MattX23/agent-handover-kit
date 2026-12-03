#!/usr/bin/env python3
# Usage: python3 install.py --project PATH --user NAME --tools claude|codex|both [--orchestration] [--base REF] [--plan-warn 90] [--plan-stop 95] [--context-warn 80] [--no-claude-hook] [--dry-run]; or --project PATH --update|--uninstall [--dry-run].
"""Install, update or uninstall agent-handover-kit in a git project.

Safe to rerun: it replaces only kit-owned files in .local/tools/ and the marked block in AGENTS.override.md,
and never touches task folders. Uninstalling leaves .local/ for the user to delete.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
START = "<!-- agent-handover-kit:start -->"
END = "<!-- agent-handover-kit:end -->"
HOOK = "claude-session-start.sh"
HOOK_COMMAND = '"$CLAUDE_PROJECT_DIR"/.local/tools/' + HOOK
CLAUDE_HOOK_OUTPUT_LIMIT = 9000
CODEX_INSTRUCTIONS_LIMIT = 32 * 1024
TOOL_NAMES = {"claude": "Claude Code", "codex": "Codex", "both": "Claude Code and Codex"}
EXCLUDE_COMMENT = "# agent-handover-kit"
EXCLUDE_PATHS = {".local/": ".local", "/AGENTS.override.md": "AGENTS.override.md", "/.claude/settings.local.json": ".claude/settings.local.json"}


def fail(message):
    sys.exit(f"install.py: {message}")


def git(project, *args):
    result = subprocess.run(["git", "-C", project, *args], capture_output=True, text=True)
    return result.returncode, result.stdout.strip()


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def tracked(project, relative):
    return git(project, "ls-files", "--error-unmatch", relative)[0] == 0


def detect_base(project):
    code, out = git(project, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    if code == 0 and out.startswith("refs/remotes/"):
        return out[len("refs/remotes/"):]
    for ref in ("origin/main", "origin/master"):
        if git(project, "rev-parse", "--verify", "--quiet", f"refs/remotes/{ref}")[0] == 0:
            return ref
    fail("could not detect the base branch; pass --base, for example --base origin/main")


def render(text, values):
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    left = sorted(set(re.findall(r"\{\{[A-Z_]+\}\}", text)))
    if left:
        fail(f"unfilled placeholders: {', '.join(left)}")
    return text


def parse_args():
    parser = argparse.ArgumentParser(description="Install or update agent-handover-kit in a git project.")
    parser.add_argument("--project", required=True, help="any path inside the target git repository")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--update", action="store_true", help="reuse the options saved in .local/tools/config.json")
    mode.add_argument("--uninstall", action="store_true", help="remove the rules block, the Claude hook entry and the git exclusions; .local/ is left for you to delete")
    parser.add_argument("--user", help="how agents refer to the person in handovers, such as a first name")
    parser.add_argument("--tools", choices=sorted(TOOL_NAMES), help="the AI tools used in this project")
    parser.add_argument("--orchestration", action="store_true", help="add the planner, orchestrator and implementer rules")
    parser.add_argument("--base", help="base ref for reviews and merge checks; detected from origin/HEAD by default")
    parser.add_argument("--plan-warn", type=int, help="plan-limit percentage at which agents wrap up (default 90)")
    parser.add_argument("--plan-stop", type=int, help="plan-limit percentage at which agents stop (default 95)")
    parser.add_argument("--context-warn", type=int, help="context-window percentage at which agents wrap up (default 80)")
    parser.add_argument("--no-claude-hook", action="store_true", help="skip the Claude Code SessionStart hook")
    parser.add_argument("--allow-tracked-override", action="store_true", help="write the rules into an AGENTS.override.md that git tracks")
    parser.add_argument("--dry-run", action="store_true", help="list the changes without making them")
    return parser.parse_args()


def resolve_options(args, project, config_path):
    saved = {}
    if args.update:
        if not os.path.isfile(config_path):
            fail("--update needs an existing install; .local/tools/config.json was not found")
        saved = json.loads(read(config_path))
    options = {
        "user": args.user or saved.get("user"),
        "tools": args.tools or saved.get("tools"),
        "orchestration": args.orchestration or saved.get("orchestration", False),
        "base": args.base or saved.get("base") or detect_base(project),
        "plan_warn": args.plan_warn or saved.get("plan_warn", 90),
        "plan_stop": args.plan_stop or saved.get("plan_stop", 95),
        "context_warn": args.context_warn or saved.get("context_warn", 80),
        "claude_hook": not args.no_claude_hook and saved.get("claude_hook", True),
        "stale_days": saved.get("stale_days", 21),
        "handover_warn_kb": saved.get("handover_warn_kb", 50),
    }
    if not options["user"] or not options["tools"]:
        fail("--user and --tools are required for a first install")
    if not 0 < options["plan_warn"] < options["plan_stop"] <= 100 or not 0 < options["context_warn"] <= 100:
        fail("thresholds must satisfy 0 < plan-warn < plan-stop <= 100 and 0 < context-warn <= 100")
    if options["tools"] == "codex":
        options["claude_hook"] = False
    return options


def rules_block(options, version):
    parts = ["header", "core", "limits", "parallel"]
    if options["orchestration"]:
        parts.append("orchestration")
    if options["tools"] == "both":
        parts.append("cross-tool")
    values = {
        "VERSION": version,
        "USER": options["user"],
        "AGENTS": TOOL_NAMES[options["tools"]],
        "BASE": options["base"],
        "PLAN_WARN": str(options["plan_warn"]),
        "PLAN_STOP": str(options["plan_stop"]),
        "CONTEXT_WARN": str(options["context_warn"]),
    }
    body = "\n\n".join(render(read(os.path.join(KIT, "rules", f"{part}.md")).strip(), values) for part in parts)
    return f"{START}\n{body}\n{END}", values


def merged_override(existing, block):
    if START in existing or END in existing:
        if existing.count(START) != 1 or existing.count(END) != 1 or existing.index(START) > existing.index(END):
            fail("AGENTS.override.md has damaged kit markers; fix or remove them by hand, then rerun")
        before, rest = existing.split(START, 1)
        after = rest.split(END, 1)[1]
        return before + block + after
    if existing.strip():
        return existing.rstrip("\n") + "\n\n" + block + "\n"
    return block + "\n"


def global_override_hook_present():
    path = os.path.expanduser("~/.claude/settings.json")
    if not os.path.isfile(path):
        return False
    text = read(path)
    return "AGENTS.override" in text or "agents-override" in text


def merged_settings(path):
    data = json.loads(read(path)) if os.path.isfile(path) else {}
    if not isinstance(data, dict):
        fail(f"{path} is not a JSON object")
    starts = data.setdefault("hooks", {}).setdefault("SessionStart", [])
    present = any(HOOK in hook.get("command", "") for group in starts for hook in group.get("hooks", []))
    if not present:
        starts.append({"hooks": [{"type": "command", "command": HOOK_COMMAND, "timeout": 10}]})
    return data, present


def override_without_block(existing):
    """Returns the override text with the kit block removed, or None when nothing else is left."""
    if existing.count(START) != 1 or existing.count(END) != 1 or existing.index(START) > existing.index(END):
        fail("AGENTS.override.md has damaged kit markers; fix or remove them by hand, then rerun")
    before, rest = existing.split(START, 1)
    after = rest.split(END, 1)[1]
    before, after = before.rstrip("\n"), after.lstrip("\n")
    if not (before + after).strip():
        return None
    return "\n\n".join(part for part in (before, after) if part).rstrip("\n") + "\n"


def settings_without_hook(path):
    """Returns the settings with the kit hook removed, or None when nothing else is left."""
    data = json.loads(read(path))
    if not isinstance(data, dict):
        fail(f"{path} is not a JSON object")
    hooks = data.get("hooks", {})
    groups = []
    for group in hooks.get("SessionStart", []):
        kept = [hook for hook in group.get("hooks", []) if HOOK not in hook.get("command", "")]
        if kept:
            groups.append(dict(group, hooks=kept))
    if groups:
        hooks["SessionStart"] = groups
    else:
        hooks.pop("SessionStart", None)
    if not hooks:
        data.pop("hooks", None)
    return data or None


def uninstall(project, dry_run):
    changes, notes, actions = [], [], []

    override_path = os.path.join(project, "AGENTS.override.md")
    override_left = os.path.isfile(override_path)
    override_text = read(override_path) if override_left else ""
    if START in override_text or END in override_text:
        remaining = override_without_block(override_text)
        if remaining is None:
            override_left = False
            changes.append("delete AGENTS.override.md (only the kit rules were in it)")
            actions.append(lambda: os.remove(override_path))
        else:
            changes.append("remove the kit block from AGENTS.override.md (your own text is kept)")
            actions.append(lambda: write(override_path, remaining))

    settings_path = os.path.join(project, ".claude", "settings.local.json")
    settings_left = os.path.isfile(settings_path)
    if settings_left and HOOK in read(settings_path):
        remaining_settings = settings_without_hook(settings_path)
        if remaining_settings is None:
            settings_left = False
            changes.append("delete .claude/settings.local.json (only the kit hook was in it)")
            actions.append(lambda: os.remove(settings_path))
        else:
            changes.append("remove the kit hook from .claude/settings.local.json (other settings kept)")
            actions.append(lambda: write(settings_path, json.dumps(remaining_settings, indent=2) + "\n"))

    still_there = {
        ".local": os.path.isdir(os.path.join(project, ".local")),
        "AGENTS.override.md": override_left,
        ".claude/settings.local.json": settings_left,
    }
    code, exclude_rel = git(project, "rev-parse", "--git-path", "info/exclude")
    exclude_path = os.path.join(project, exclude_rel)
    lines = read(exclude_path).splitlines() if os.path.isfile(exclude_path) else []
    if EXCLUDE_COMMENT in lines:
        start = lines.index(EXCLUDE_COMMENT)
        end = start + 1
        while end < len(lines) and lines[end] in EXCLUDE_PATHS:
            end += 1
        kit_lines = lines[start + 1:end]
        kept = [line for line in kit_lines if still_there[EXCLUDE_PATHS[line]]]
        removed = [line for line in kit_lines if line not in kept]
        if removed:
            new_lines = lines[:start] + ([EXCLUDE_COMMENT] + kept if kept else []) + lines[end:]
            changes.append(f"remove {', '.join(removed)} from {os.path.relpath(exclude_path, project)}")
            actions.append(lambda: write(exclude_path, "\n".join(new_lines) + ("\n" if new_lines else "")))
        for line in kept:
            notes.append(f"kept {line} in {os.path.relpath(exclude_path, project)} because {EXCLUDE_PATHS[line]} still exists")

    if still_there[".local"]:
        notes.append(".local/ is left in place with its handovers. Delete it yourself when you no longer need them, then rerun --uninstall to remove its exclusion")

    if not changes:
        print(f"Nothing of the kit's left to remove in {project}.")
    else:
        print(("Would make" if dry_run else "Making") + f" these changes in {project}:")
        for change in changes:
            print(f"- {change}")
    for note in notes:
        print(f"Note: {note}")
    if not dry_run:
        for action in actions:
            action()
    return 0


def main():
    args = parse_args()
    code, project = git(os.path.abspath(args.project), "rev-parse", "--show-toplevel")
    if code != 0:
        fail(f"{args.project} is not inside a git repository")
    if args.uninstall:
        return uninstall(project, args.dry_run)
    local = os.path.join(project, ".local")
    tools = os.path.join(local, "tools")
    config_path = os.path.join(tools, "config.json")
    if os.path.isdir(local) and not os.path.isfile(config_path):
        fail(".local/ already exists and was not created by this kit; ask the user what to do with it")
    if tracked(project, ".local"):
        fail(".local/ is tracked by git; ask the user what to do with it")

    options = resolve_options(args, project, config_path)
    version = read(os.path.join(KIT, "VERSION")).strip()
    block, values = rules_block(options, version)

    override_path = os.path.join(project, "AGENTS.override.md")
    override_tracked = tracked(project, "AGENTS.override.md")
    if override_tracked and not args.allow_tracked_override:
        fail("AGENTS.override.md is tracked by git, so the rules would be committed; ask the user, then rerun with --allow-tracked-override if they agree")
    existing = read(override_path) if os.path.isfile(override_path) else ""
    new_override = merged_override(existing, block)

    hook_note = None
    if options["claude_hook"] and global_override_hook_present():
        options["claude_hook"] = False
        hook_note = "skipped the Claude hook: ~/.claude/settings.json already loads AGENTS.override.md"
    settings_path = os.path.join(project, ".claude", "settings.local.json")
    if options["claude_hook"]:
        settings, hook_present = merged_settings(settings_path)

    code, exclude_rel = git(project, "rev-parse", "--git-path", "info/exclude")
    exclude_path = os.path.join(project, exclude_rel)
    exclude_text = read(exclude_path) if os.path.isfile(exclude_path) else ""
    wanted = [".local/"]
    if not override_tracked:
        wanted.append("/AGENTS.override.md")
    if options["claude_hook"] and not tracked(project, ".claude/settings.local.json"):
        wanted.append("/.claude/settings.local.json")
    missing = [line for line in wanted if line not in exclude_text.splitlines()]

    changes = [
        f"create .local/work/ and .local/archive/ if missing",
        f"write .local/tools/work_status.py, HANDOVER_TEMPLATE.md, BRIEF_TEMPLATE.md and config.json (kit {version})",
        f"{'update the kit block in' if START in existing else 'add the kit rules to' if existing else 'create'} AGENTS.override.md ({len(block)} characters of rules: {TOOL_NAMES[options['tools']]}, base {options['base']}, limits {options['plan_warn']}/{options['plan_stop']}% plan, {options['context_warn']}% context{', orchestration' if options['orchestration'] else ''})",
    ]
    if missing:
        changes.append(f"add {', '.join(missing)} to {os.path.relpath(exclude_path, project)}")
    if options["claude_hook"]:
        changes.append(f"write .local/tools/{HOOK}")
        if not hook_present:
            changes.append("add a SessionStart hook to .claude/settings.local.json (existing settings kept)")

    notes = [hook_note] if hook_note else []
    if options["claude_hook"] and len(new_override) > CLAUDE_HOOK_OUTPUT_LIMIT:
        notes.append("AGENTS.override.md is too long for the hook to load whole; Claude will be told to read it instead")
    agents_md = os.path.join(project, "AGENTS.md")
    if options["tools"] != "claude":
        size = len(new_override.encode()) + (os.path.getsize(agents_md) if os.path.isfile(agents_md) else 0)
        if size > CODEX_INSTRUCTIONS_LIMIT:
            notes.append(f"AGENTS.md and AGENTS.override.md total {size} bytes, above Codex's default 32 KiB instruction limit (project_doc_max_bytes)")

    print(("Would make" if args.dry_run else "Making") + f" these changes in {project}:")
    for change in changes:
        print(f"- {change}")
    for note in notes:
        print(f"Note: {note}")
    if args.dry_run:
        return 0

    for folder in ("work", "archive", "tools"):
        os.makedirs(os.path.join(local, folder), exist_ok=True)
    shutil.copyfile(os.path.join(KIT, "tools", "work_status.py"), os.path.join(tools, "work_status.py"))
    for name in ("HANDOVER_TEMPLATE.md", "BRIEF_TEMPLATE.md"):
        write(os.path.join(tools, name), render(read(os.path.join(KIT, "templates", name)), values))
    saved = dict(options, kit_version=version)
    write(config_path, json.dumps(saved, indent=2) + "\n")
    write(override_path, new_override)
    if missing:
        prefix = "" if not exclude_text or exclude_text.endswith("\n") else "\n"
        write(exclude_path, exclude_text + prefix + EXCLUDE_COMMENT + "\n" + "\n".join(missing) + "\n")
    if options["claude_hook"]:
        hook_path = os.path.join(tools, HOOK)
        shutil.copyfile(os.path.join(KIT, "hooks", HOOK), hook_path)
        os.chmod(hook_path, 0o755)
        if not hook_present:
            write(settings_path, json.dumps(settings, indent=2) + "\n")

    print(flush=True)
    subprocess.run([sys.executable, os.path.join(tools, "work_status.py")], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
