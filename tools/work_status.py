# Usage: python3 .local/tools/work_status.py  Regenerates .local/INDEX.md and flags tasks needing a decision (agent-handover-kit).
import json
import os
import re
import subprocess
import sys
import time
from datetime import date

TOOLS = os.path.dirname(os.path.abspath(__file__))
LOCAL = os.path.dirname(TOOLS)
ROOT = os.path.dirname(LOCAL)
KNOWN = {"INDEX.md", "work", "tools", "archive", ".DS_Store"}
FIELDS = ("Status", "Active", "Branch", "Updated", "Summary", "Done when")


def load_config():
    path = os.path.join(TOOLS, "config.json")
    config = {}
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
    return {
        "user": config.get("user") or "the user",
        "base": config.get("base") or "origin/main",
        "stale_days": int(config.get("stale_days", 21)),
        "handover_warn_kb": int(config.get("handover_warn_kb", 50)),
    }


CONFIG = load_config()


def git(*args):
    result = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True)
    return result.returncode, result.stdout.strip()


def ref_exists(ref):
    return git("rev-parse", "--verify", "--quiet", ref)[0] == 0


def branch_state(branch):
    if not branch or branch.startswith("<"):
        return None, "no branch recorded"
    local, remote = f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"
    ref = local if ref_exists(local) else remote if ref_exists(remote) else None
    if ref is None:
        return "gone", "branch no longer exists locally or on origin"
    base = CONFIG["base"]
    if not ref_exists(base):
        return None, f"{base} unknown"
    if git("merge-base", "--is-ancestor", ref, base)[0] != 0:
        return None, "not merged"
    tip = git("rev-parse", ref)[1]
    # A tip on the base's first-parent line means a branch with no commits of its own (or a fast-forward), not a merge.
    if tip in git("rev-list", "--first-parent", base)[1].split():
        return None, "no commits of its own, or fast-forwarded"
    return "merged", f"branch is merged into {base}"


def human_size(total):
    for unit in ("B", "KB", "MB", "GB"):
        if total < 1024:
            return f"{total:.0f} {unit}"
        total /= 1024
    return f"{total:.1f} TB"


def folder_size(path):
    total = 0
    for base, _, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(base, name))
            except OSError:
                pass
    return human_size(total)


def read_header(path):
    fields = {}
    with open(path, encoding="utf-8") as handle:
        head = handle.read(4000)
    title = re.search(r"^# (.+)$", head, re.M)
    for field in FIELDS:
        match = re.search(rf"^{re.escape(field)}:\s*(.*)$", head, re.M)
        fields[field] = match.group(1).strip() if match else ""
    fields["title"] = title.group(1).strip() if title else ""
    branch = re.match(r"(\S+)", fields["Branch"])
    fields["branch"] = branch.group(1) if branch else ""
    return fields


def main():
    user = CONFIG["user"]
    work = os.path.join(LOCAL, "work")
    tasks, flags = [], []
    for slug in sorted(os.listdir(work)) if os.path.isdir(work) else []:
        folder = os.path.join(work, slug)
        handover = os.path.join(folder, "HANDOVER.md")
        if not os.path.isdir(folder):
            continue
        if not os.path.isfile(handover):
            flags.append(f"MISSING HANDOVER  work/{slug}: create HANDOVER.md from tools/HANDOVER_TEMPLATE.md")
            continue
        info = read_header(handover)
        age = int((time.time() - os.path.getmtime(handover)) // 86400)
        size = folder_size(folder)
        state, note = branch_state(info["branch"])
        tasks.append((slug, info, size))
        status = info["Status"].lower()
        if status == "complete" or state in ("merged", "gone"):
            reason = "status is complete" if status == "complete" else note
            flag = f"COMPLETE?  work/{slug} ({size}): {reason}. Ask {user} whether to archive it and delete its working files."
            with open(handover, encoding="utf-8") as handle:
                if "Prune declined:" in handle.read():
                    flag += " (a prune was declined before; ask again only if this evidence is new)"
            flags.append(flag)
        elif age >= CONFIG["stale_days"] and status != "blocked":
            flags.append(f"STALE      work/{slug}: handover not updated for {age} days. Ask {user} whether it is still active.")
        handover_bytes = os.path.getsize(handover)
        if handover_bytes > CONFIG["handover_warn_kb"] * 1024:
            flags.append(f"LARGE      work/{slug}: HANDOVER.md is {human_size(handover_bytes)}. Move finished detail into HISTORY.md in the same folder.")

    unfiled = sorted(name for name in os.listdir(LOCAL) if name not in KNOWN) if os.path.isdir(LOCAL) else []
    for name in unfiled:
        flags.append(f"UNFILED    .local/{name}: move it into a task folder, or ask {user} to delete it.")

    archive = os.path.join(LOCAL, "archive")
    archived = sorted(os.listdir(archive)) if os.path.isdir(archive) else []
    code, fetch_path = git("rev-parse", "--git-path", "FETCH_HEAD")
    fetched = os.path.join(ROOT, fetch_path) if code == 0 else ""
    fetch_age = int((time.time() - os.path.getmtime(fetched)) // 86400) if fetched and os.path.exists(fetched) else None

    lines = [
        "# Work index",
        "",
        f"Generated by `python3 .local/tools/work_status.py` on {date.today().isoformat()}. Do not edit; update each task's HANDOVER.md instead.",
        "",
        "## Tasks",
        "",
    ]
    lines += [f"- **{slug}** ({info['Status'] or 'no status'}, active: {info['Active'] or 'unknown'}, branch {info['branch'] or 'none'}, updated {info['Updated'] or 'unknown'}, {size}): {info['Summary'] or info['title']}"
              for slug, info, size in tasks] or ["- None."]
    lines += ["", "## Needs a decision", ""] + ([f"- {flag}" for flag in flags] or ["- Nothing."])
    lines += ["", "## Archived", ""] + ([f"- {name}" for name in archived] or ["- None."])
    if fetch_age is not None and fetch_age > 1:
        lines += ["", f"Merge checks use {CONFIG['base']} as last fetched {fetch_age} days ago."]
    os.makedirs(LOCAL, exist_ok=True)
    with open(os.path.join(LOCAL, "INDEX.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
