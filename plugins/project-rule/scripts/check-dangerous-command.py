#!/usr/bin/env python3
"""Decide whether a Bash command is dangerous enough to block.

Reads the command on stdin. Prints the reason and exits 2 when it must be
blocked, exits 0 otherwise. Used by block-dangerous-commands.sh.

Scope: block what cannot be undone and is never part of normal local work.
- rm -r on /, a top-level directory, $HOME or a direct child of it, system dirs
- rm -r or DROP DATABASE/SCHEMA run on another machine (kubectl/ssh/remote docker)
- DROP DATABASE/SCHEMA against a non-local or unknown database host
- force push to main/master
- chmod -R 777 /, fork bomb, mkfs, raw writes to disk devices
Allowed on purpose: rm -r of temp, build, worktree and other nested paths;
DROP DATABASE/SCHEMA on 127.0.0.1, localhost, a Unix socket or a local docker
container. Text that only mentions these commands (heredoc bodies written to
a file or text tool, grep patterns, commit messages) is ignored; heredoc bodies
fed to a shell, ssh/kubectl/docker or a SQL client are checked as commands.
"""
import os
import re
import subprocess
import sys
from typing import Iterator, List, Optional, Tuple

HOME = os.path.expanduser("~").rstrip("/")

HEREDOC_START = re.compile(r"<<(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")

# Commands that run their argument on another machine.
REMOTE_MARKERS = re.compile(
    r"\bkubectl\b|\bssh\b|\bgcloud\b[^\n]*\bssh\b|\brex\s+-S\b|\bpgrytass\b"
    r"|\bdocker\s+(?:-c|--context)[\s=]+(?!default\b)|\bDOCKER_HOST=(?!unix:)"
    r"|\bexec\b[^\n]*\s--\s"  # kubectl-style exec called through a shell function
)

# Remote paths that are scratch space everywhere.
REMOTE_SCRATCH = re.compile(r"^(/tmp|/var/tmp|/private/tmp)/[^/]")

# First words of a segment that only read or print text.
TEXT_TOOLS = {
    "grep", "egrep", "rg", "sed", "awk", "echo", "printf", "cat", "head", "tail",
    "less", "jq", "git", "gh", "python", "python3", "node", "perl", "ruby", "wc",
    "sort", "cut", "tr", "diff", "ls", "find", "test", "[", "[[",
}

# Heredoc consumers whose body runs as commands or SQL.
SHELL_RUNNERS = {"bash", "sh", "zsh", "dash", "ksh", "ssh", "kubectl", "docker", "xargs", "eval", "source", "."}
SQL_CLIENTS = {"psql", "mysql", "mariadb", "sqlcmd", "pgrytass", "sqlite3"}

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1", "0.0.0.0", "host.docker.internal"}

SYSTEM_PREFIXES = (
    "/System", "/usr", "/bin", "/sbin", "/etc", "/private/etc", "/private/var/db",
    "/Library",
)

# Home-level entries that are scratch by name: ~/.foo-tmp, ~/tmp-x, ~/run.log
HOME_SCRATCH = re.compile(r"(^|[-_.])(tmp|temp)([-_.]|$)|\.log$", re.I)


def split_heredocs(command: str) -> Tuple[str, List[Tuple[str, str]]]:
    """Separate heredoc bodies from the command line.

    Returns the command without bodies, plus (header line, body) pairs for
    every heredoc. Bodies fed to a file or text tool are data; bodies fed to a
    shell, remote runner or database client are checked by problems().
    """
    out: List[str] = []
    heredocs: List[Tuple[str, str]] = []
    pending: List[Tuple[bool, str]] = []
    header = ""
    body: List[str] = []
    for line in command.split("\n"):
        if pending:
            strip_tabs, delim = pending[0]
            if (line.lstrip("\t") if strip_tabs else line) == delim:
                heredocs.append((header, "\n".join(body)))
                body = []
                pending = pending[1:]
            else:
                body.append(line)
            continue
        out.append(line)
        pending = [(m.group(1) == "-", m.group(3)) for m in HEREDOC_START.finditer(line)]
        header = line
    if pending:
        heredocs.append((header, "\n".join(body)))
    return "\n".join(out), heredocs


def split_segments(command: str) -> List[str]:
    """Split on ; & | and newlines that are outside quotes."""
    segments: List[str] = []
    buf: List[str] = []
    quote: Optional[str] = None
    escaped = False
    for ch in command:
        if escaped:
            buf.append(ch)
            escaped = False
        elif ch == "\\" and quote != "'":
            buf.append(ch)
            escaped = True
        elif quote:
            buf.append(ch)
            if ch == quote:
                quote = None
        elif ch in ("'", '"'):
            buf.append(ch)
            quote = ch
        elif ch in ";&|\n":
            segments.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    segments.append("".join(buf))
    return [s.strip() for s in segments if s.strip()]


def first_word(segment: str) -> str:
    words = [w for w in re.split(r"\s+", segment) if w]
    rest = [w for w in words if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w)]
    while rest and rest[0] in ("sudo", "env", "command", "exec", "time", "heavy", "(", "{", "!"):
        rest = rest[1:]
    return rest[0].lstrip("({") if rest else ""


def normalize_path(raw: str) -> str:
    path = raw.replace("'", "").replace('"', "")
    path = re.sub(r"^(~|\$HOME|\$\{HOME\})(?=/|$)", HOME, path)
    path = re.sub(r"(/\*|/\.)+$", "", path)
    path = re.sub(r"/+", "/", path)
    return path.rstrip("/") or "/"


def is_dangerous_rm_target(raw: str) -> bool:
    path = normalize_path(raw)
    if path in ("/", "/*"):
        return True
    if not path.startswith("/"):
        return False
    # /$VAR with VAR unset collapses to /
    if re.match(r"^/\$", path):
        return True
    parts = [p for p in path.split("/") if p]
    if len(parts) <= 1:
        return True
    if parts[0] == "Users" and len(parts) <= 2:
        return True
    if path == HOME:
        return True
    if os.path.dirname(path) == HOME:
        return not HOME_SCRATCH.search(os.path.basename(path))
    return any(path == p or path.startswith(p + "/") for p in SYSTEM_PREFIXES) and len(parts) <= 2


RM_CALL = re.compile(r"(?:^|[\s;&|(`'\"])rm\s+([^;&|)`\n]*)")


def rm_problems(text: str, remote: bool) -> Iterator[str]:
    for m in RM_CALL.finditer(text):
        tokens = m.group(1).split()
        flags = [t for t in tokens if t.startswith("-")]
        recursive = any(
            t in ("--recursive",) or (not t.startswith("--") and re.search(r"[rR]", t))
            for t in flags
        )
        if not recursive:
            continue
        targets = [
            t.strip("'\"") for t in tokens
            if not t.startswith("-") and not re.match(r"^\d*[<>]", t) and t.strip("'\"")
        ]
        if remote:
            unsafe = [t for t in targets if t.startswith(("/", "~", "$")) and not REMOTE_SCRATCH.match(t)]
            if unsafe:
                yield "rm -r on a remote machine: " + " ".join(unsafe)
            continue
        for t in targets:
            if is_dangerous_rm_target(t):
                yield "rm -r on a top-level, home or system path: " + t


HOST_FLAG = re.compile(r"(?:^|\s)(?:-h|--host|-S|-H)(?:\s+|=)['\"]?([^\s'\",;-][^\s'\",;]*)")
URL_HOST = re.compile(r"://(?:[^@/\s'\"]*@)?(\[[^\]]+\]|[^:/\s'\"?]+)")


def hosts_in(segment: str, command: str) -> List[str]:
    hosts = [m.group(1) for m in HOST_FLAG.finditer(segment)]
    hosts += [m.group(1).strip("[]") for m in URL_HOST.finditer(segment)]
    env = re.findall(r"\bPGHOST=['\"]?([^\s'\";]+)", command)
    return hosts + env


def drop_problems(segment: str, command: str, remote: bool) -> Iterator[str]:
    if not re.search(r"\bDROP\s+(DATABASE|SCHEMA)\b", segment, re.I):
        return
    if first_word(segment) in TEXT_TOOLS and not re.search(r"\b(psql|mysql|mariadb|sqlcmd)\b", segment):
        return
    if remote:
        yield "DROP DATABASE/SCHEMA on a remote machine"
        return
    for host in hosts_in(segment, command):
        h = host.split(":")[0] if host.count(":") == 1 else host
        if h.startswith("/"):
            continue  # Unix socket directory
        if h not in LOCAL_HOSTS:
            yield "DROP DATABASE/SCHEMA against a non-local host: " + host
            return


def current_branch(cwd: str) -> str:
    try:
        return subprocess.run(
            ["git", "-C", cwd or ".", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=3,
        ).stdout.strip()
    except Exception:
        return ""


def push_problems(segment: str, cwd: str) -> Iterator[str]:
    m = re.search(r"\bgit\b(?:\s+-C\s+\S+)?\s+push\b(.*)", segment)
    if not m:
        return
    args = m.group(1).split()
    force = any(
        a in ("--force", "--force-with-lease") or a.startswith("--force-with-lease=")
        or (re.match(r"^-[a-zA-Z]+$", a) and "f" in a)
        for a in args
    )
    positional = [a for a in args if not a.startswith("-") and not a.startswith("2>") and a != ">"]
    refspecs = positional[1:]
    plus_main = any(re.match(r"^\+.*\b(main|master)$", r) for r in refspecs)
    to_main = any(re.search(r"(^|:)(refs/heads/)?(main|master)$", r.lstrip("+")) for r in refspecs)
    if plus_main or (force and to_main):
        yield "force push to main/master"
    elif force and (not refspecs or refspecs == ["HEAD"]) and current_branch(cwd) in ("main", "master"):
        yield "force push of the current branch, which is main/master"


OTHER_PATTERNS = [
    (r"chmod\s+-R\s+777\s+/(\s|$)", "chmod -R 777 /"),
    (r":\(\)\s*\{\s*:\|:\s*&\s*\}\s*;", "fork bomb"),
    (r"\bmkfs\.", "mkfs"),
    (r">\s*/dev/(sd|disk|rdisk|nvme|hd)", "write to a disk device"),
    (r"\bdd\s+[^\n]*of=/dev/(sd|disk|rdisk|nvme|hd)", "dd to a disk device"),
]


def heredoc_problems(heredocs: List[Tuple[str, str]], command: str, cwd: str, depth: int) -> List[str]:
    found: List[str] = []
    for header, body in heredocs:
        segment = next((seg for seg in split_segments(header) if "<<" in seg), header)
        runner = first_word(segment)
        remote = bool(REMOTE_MARKERS.search(segment))
        sql = runner in SQL_CLIENTS or bool(re.search(r"\b(psql|mysql|mariadb|sqlcmd|pgrytass)\b", segment))
        if sql:
            found += list(drop_problems(segment + " " + body.replace("\n", " "), command, remote))
        if runner in SHELL_RUNNERS or remote:
            found += [
                ("remote: " if remote else "") + p
                for p in problems(body, cwd, depth + 1, force_remote=remote)
            ]
    return found


def problems(command: str, cwd: str, depth: int = 0, force_remote: bool = False) -> List[str]:
    text, heredocs = split_heredocs(command)
    found: List[str] = []
    for segment in split_segments(text):
        remote = force_remote or bool(REMOTE_MARKERS.search(segment))
        found += list(rm_problems(segment, remote))
        found += list(drop_problems(segment, text, remote))
        found += list(push_problems(segment, cwd))
    if depth < 3:
        found += heredoc_problems(heredocs, text, cwd, depth)
    # Unambiguous patterns are checked on the raw command, heredoc bodies included.
    found += [label for pattern, label in OTHER_PATTERNS if re.search(pattern, command)]
    return found


def main() -> int:
    command = sys.stdin.read()
    cwd = sys.argv[1] if len(sys.argv) > 1 else ""
    found = problems(command, cwd)
    if not found:
        return 0
    print("BLOCKED: " + "; ".join(dict.fromkeys(found)), file=sys.stderr)
    print("Command: " + command[:500], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
