#!/usr/bin/env python3
"""Decide whether a Bash command is dangerous enough to block.

Reads the command on stdin. Prints the reason and exits 2 when it must be
blocked, exits 0 otherwise. Used by block-dangerous-commands.sh.

Scope: block what cannot be undone and is never part of normal local work.
- rm -r on /, a top-level directory, $HOME or a direct child of it, system dirs
- rm -r or DROP DATABASE/SCHEMA run on another machine (kubectl/ssh/remote docker)
- DROP DATABASE/SCHEMA against a non-local or unknown database host: a host in
  a variable, a wrapper script or function whose target is not visible here,
  PGHOST/PGSERVICE pointing elsewhere (fails closed)
- rm -r whose target cannot be resolved: .., ~user, $(...), backticks, a bare
  $VAR not assigned in the same command
- data piped or fed by heredoc into a shell or SQL client is checked as such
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
    "sort", "cut", "tr", "diff", "ls", "find", "test", "[", "[[", "for", "case",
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


def split_segments(command: str, pipes: bool = True) -> List[str]:
    """Split on ; & || and newlines outside quotes; also on | when pipes is True."""
    segments: List[str] = []
    buf: List[str] = []
    quote: Optional[str] = None
    escaped = False
    for i, ch in enumerate(command):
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
        elif ch == "|" and not pipes and command[i + 1 : i + 2] != "|" and command[i - 1 : i] != "|":
            buf.append(ch)
        elif ch in ";&|\n":
            segments.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    segments.append("".join(buf))
    return [s.strip() for s in segments if s.strip()]


SHELL_KEYWORDS = ("sudo", "env", "command", "exec", "time", "heavy", "(", "{", "!",
                  "do", "then", "else", "elif", "while", "until", "if")


def first_word(segment: str) -> str:
    words = [w for w in re.split(r"\s+", segment) if w]
    rest: List[str] = []
    for i, w in enumerate(words):
        sub = re.match(r"^[A-Za-z_][A-Za-z0-9_]*=\$\((.+)$", w)
        if sub:  # X=$(cmd ...): the command is cmd
            rest = [sub.group(1)] + words[i + 1 :]
            break
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w):
            rest = words[i:]
            break
    while rest and rest[0] in SHELL_KEYWORDS:
        rest = rest[1:]
    word = rest[0].lstrip("({") if rest else ""
    return os.path.basename(word) if "/" in word and not word.startswith("$") else word


ASSIGNMENT = re.compile(r"(?:^|[\s;&|(])([A-Za-z_][A-Za-z0-9_]*)=(\"[^\"]*\"|'[^']*'|[^\s;&|]+)")
FUNCTION = re.compile(r"(?:^|[\s;&|])([A-Za-z_][A-Za-z0-9_]*)\s*\(\)\s*\{([^}]*)\}")


def resolve_aliases(segment: str, command: str) -> str:
    """Expand $VAR or a shell function used as the command word, when defined in the command."""
    word = first_word(segment)
    variables = {m.group(1): m.group(2).strip("'\"") for m in ASSIGNMENT.finditer(command)}
    functions = {m.group(1): m.group(2).strip().rstrip(";") for m in FUNCTION.finditer(command)}
    var = re.fullmatch(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?", word)
    if var and var.group(1) in variables:
        return segment.replace(word, variables[var.group(1)], 1)
    if word in functions:
        return segment.replace(word, functions[word], 1)
    return segment


def normalize_path(raw: str) -> str:
    path = raw.replace("'", "").replace('"', "")
    path = re.sub(r"^(~|\$HOME|\$\{HOME\})(?=/|$)", HOME, path)
    path = re.sub(r"(/\*|/\.)+$", "", path)
    path = re.sub(r"/+", "/", path)
    if path.startswith("/"):
        path = os.path.normpath(path)  # resolve /tmp/../ before classifying
    return path.rstrip("/") or "/"


def is_dangerous_rm_target(raw: str) -> bool:
    path = normalize_path(raw)
    if path in ("/", "/*"):
        return True
    # Targets whose real path cannot be known here: ~user, $(...), `...`, a bare $VAR
    if re.match(r"^~[^/]", path) or "$(" in path or "`" in path:
        return True
    if re.fullmatch(r"\$\{?[A-Za-z_][A-Za-z0-9_]*\}?", path):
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


RM_CALL = re.compile(r"(?:^|[\s;&|(`'\"/\\])['\"]?rm['\"]?\s+([^;&|)`\n]*)")


def resolve_var(target: str, command: str) -> str:
    m = re.fullmatch(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?(/.*)?", target)
    if not m:
        return target
    values = [a.group(2).strip("'\"") for a in ASSIGNMENT.finditer(command) if a.group(1) == m.group(1)]
    if not values:
        return target
    value = values[-1]
    if value.startswith("$(mktemp"):
        value = "/tmp/mktemp"
    return value + (m.group(2) or "")


def rm_problems(text: str, remote: bool, command: str = "") -> Iterator[str]:
    for m in RM_CALL.finditer(text):
        if text[m.end() : m.end() + 1] == "`":
            yield "rm -r on a command-substitution target"
            continue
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
            if is_dangerous_rm_target(resolve_var(t, command or text)):
                yield "rm -r on a top-level, home or system path: " + t


HOST_FLAG = re.compile(r"(?:^|\s)(?:-h|--host|-S|-H)(?:\s+|=)['\"]?([^\s'\",;-][^\s'\",;]*)")
URL_HOST = re.compile(r"://(?:[^@/\s'\"]*@)?(\[[^\]]+\]|[^:/\s'\"?]+)")


def hosts_in(segment: str, command: str) -> List[str]:
    hosts = [m.group(1) for m in HOST_FLAG.finditer(segment)]
    hosts += [m.group(1).strip("[]") for m in URL_HOST.finditer(segment)]
    env = re.findall(r"\bPGHOST=['\"]?([^\s'\";]+)", command)
    return hosts + env


SQL_CLIENT_WORDS = re.compile(r"\b(psql|mysql|mariadb|sqlcmd|sqlite3|pgrytass)\b")
# Connection target held in a variable: its host cannot be known here.
VARIABLE_TARGET = re.compile(
    r"(?:-d|--dbname|--url|-S|-h|--host)[\s=]+['\"]?\$|\$\{?(?:DATABASE_URL|DB_URL|DB_HOST|PG\w+)\b"
)
LOCAL_RUNNERS = {"psql", "mysql", "mariadb", "sqlcmd", "sqlite3", "docker", "dropdb"}


def drop_problems(segment: str, command: str, remote: bool) -> Iterator[str]:
    if not re.search(r"\bDROP\s+(DATABASE|SCHEMA)\b", segment, re.I):
        return
    segment = resolve_aliases(segment, command)
    if first_word(segment) in TEXT_TOOLS:
        return
    if remote:
        yield "DROP DATABASE/SCHEMA on a remote machine"
        return
    hosts = hosts_in(segment, command)
    for host in hosts:
        h = host.split(":")[0] if host.count(":") == 1 else host
        if h.startswith("/"):
            continue  # Unix socket directory
        if h not in LOCAL_HOSTS:
            yield "DROP DATABASE/SCHEMA against a non-local host: " + host
            return
    if hosts:
        return
    # No explicit host: allowed only for a known client on its default local socket.
    pghost = os.environ.get("PGHOST", "")
    if VARIABLE_TARGET.search(segment):
        yield "DROP DATABASE/SCHEMA against a host held in a variable"
    elif first_word(segment) not in LOCAL_RUNNERS:
        yield "DROP DATABASE/SCHEMA through an unknown command: " + first_word(segment)
    elif pghost and pghost not in LOCAL_HOSTS and not pghost.startswith("/"):
        yield "DROP DATABASE/SCHEMA with PGHOST set to " + pghost
    elif os.environ.get("PGSERVICE"):
        yield "DROP DATABASE/SCHEMA through PGSERVICE " + os.environ["PGSERVICE"]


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


def consumers(pipeline: str) -> Tuple[bool, bool, bool, str]:
    """For a pipeline, report (shell consumer, SQL consumer, remote, SQL stage)."""
    stages = split_segments(pipeline)
    words = [first_word(st) for st in stages]
    remote = bool(REMOTE_MARKERS.search(pipeline))
    sql_stage = next(
        (
            st for st in stages[1:]
            if first_word(st) in SQL_CLIENTS
            or (first_word(st) in ("docker", "kubectl", "ssh") and SQL_CLIENT_WORDS.search(st))
        ),
        "",
    )
    shell = any(w in SHELL_RUNNERS for w in words[1:]) or (remote and len(stages) > 1)
    return shell, bool(sql_stage), remote, sql_stage


def heredoc_problems(heredocs: List[Tuple[str, str]], command: str, cwd: str, depth: int) -> List[str]:
    found: List[str] = []
    for header, body in heredocs:
        pipeline = next((pl for pl in split_segments(header, pipes=False) if "<<" in pl), header)
        shell, sql, remote, sql_stage = consumers(pipeline)
        shell = shell or first_word(pipeline) in SHELL_RUNNERS or remote
        if sql:
            found += list(drop_problems(sql_stage + " " + body.replace("\n", " "), command, remote))
        elif first_word(pipeline) in SQL_CLIENTS or SQL_CLIENT_WORDS.search(pipeline):
            found += list(drop_problems(pipeline + " " + body.replace("\n", " "), command, remote))
        if shell:
            found += [
                ("remote: " if remote else "") + p
                for p in problems(body, cwd, depth + 1, force_remote=remote)
            ]
    return found


def pipeline_problems(pipeline: str, command: str, force_remote: bool) -> List[str]:
    """Data piped into a shell or SQL client is checked as commands or SQL."""
    if len(split_segments(pipeline)) < 2:
        return []
    shell, sql, remote, sql_stage = consumers(pipeline)
    remote = remote or force_remote
    found: List[str] = []
    if shell:
        found += list(rm_problems(pipeline, remote, command))
    if sql:
        found += list(drop_problems(sql_stage + " " + pipeline, command, remote))
    return found


def problems(command: str, cwd: str, depth: int = 0, force_remote: bool = False) -> List[str]:
    text, heredocs = split_heredocs(command)
    found: List[str] = []
    for pipeline in split_segments(text, pipes=False):
        found += pipeline_problems(pipeline, text, force_remote)
        for segment in split_segments(pipeline):
            remote = force_remote or bool(REMOTE_MARKERS.search(segment))
            found += list(rm_problems(segment, remote, text))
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
