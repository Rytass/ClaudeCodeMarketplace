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
- rm -r whose target cannot be resolved: ~user, $(...), backticks, a bare
  $VAR not assigned earlier in the command, .. with an unknown working dir;
  relative targets are resolved against the hook cwd and any literal cd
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
import shlex
import subprocess
import sys
from typing import Dict, Iterator, List, Optional, Tuple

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
    "/Library", "/var", "/private/var",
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


ASSIGNMENT_WORD = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", re.S)
LEADING_ASSIGNMENT = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=")
FUNCTION = re.compile(r"(?:^|[\s;&|])([A-Za-z_][A-Za-z0-9_]*)\s*\(\)\s*\{([^}]*)\}")
VAR_REF = re.compile(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?")
BARE_VAR = re.compile(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?")
MKTEMP = re.compile(r"\$\(mktemp\b[^)]*\)")
UNKNOWN = "\x00unknown"
# Set by the harness or the OS and never empty in practice.
KNOWN_ENV_PREFIXES = {"TMPDIR", "CLAUDE_JOB_DIR", "CLAUDE_PROJECT_DIR", "PWD", "HOME"}


def shell_words(segment: str) -> List[str]:
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


class Context:
    """What earlier segments of the command established: variables and the cwd."""

    def __init__(self, cwd: str, functions: Dict[str, str]) -> None:
        self.cwd = os.path.normpath(cwd) if cwd.startswith("/") else ""  # "" = unknown
        # Known environment prefixes expand to their real value, never trusted blindly
        self.variables: Dict[str, str] = {
            name: os.environ[name].rstrip("/") or "/"
            for name in KNOWN_ENV_PREFIXES if os.environ.get(name, "").startswith("/")
        }
        self.variables["HOME"] = HOME
        self.variables["PWD"] = self.cwd or UNKNOWN
        self.loop_values: Dict[str, List[str]] = {}
        self.functions = functions

    def expand(self, text: str) -> str:
        """Substitute variables that hold a known literal value; leave the rest."""
        def sub(m: "re.Match[str]") -> str:
            value = self.variables.get(m.group(1), UNKNOWN)
            return m.group(0) if value == UNKNOWN else value
        return VAR_REF.sub(sub, text)

    def literal(self, value: str) -> str:
        expanded = self.expand(value)
        if "`" in expanded or "$(" in expanded:
            return UNKNOWN
        refs = list(VAR_REF.finditer(expanded))
        if not refs:
            return expanded
        # Keep $TMPDIR/x and the like: a known, non-empty prefix
        if len(refs) == 1 and refs[0].start() == 0 and refs[0].group(1) in KNOWN_ENV_PREFIXES:
            return expanded
        return UNKNOWN

    def observe(self, segment: str) -> None:
        """Record plain assignments (X=..., export X=...) and literal cd."""
        words = shell_words(MKTEMP.sub("/tmp/mktemp", segment))
        if words[:1] == ["export"]:
            words = words[1:]
        lead = LEADING_ASSIGNMENT.match(segment)
        if words and all(ASSIGNMENT_WORD.match(w) for w in words):
            for w in words:
                name, value = ASSIGNMENT_WORD.match(w).groups()  # type: ignore[union-attr]
                self.variables[name] = self.literal(value)
        elif lead and ("$(" in segment or "`" in segment):
            self.variables[lead.group(1)] = UNKNOWN
        elif len(words) >= 3 and words[0] == "for" and words[2] == "in":
            items = [w.rstrip(";") for w in words[3:] if w.rstrip(";") and w not in ("do", ";")]
            items = items[: items.index("do")] if "do" in items else items
            literal = [self.literal(i) for i in items]
            plain = bool(items) and all(v != UNKNOWN and not re.search(r"://|=|[*?]", v) for v in literal)
            # Every item is checked by rm (resolve_targets); DB names only need to be plain
            self.variables[words[1]] = literal[0] if plain else UNKNOWN
            self.loop_values[words[1]] = literal if plain else []
        elif words[:1] in (["pushd"], ["popd"]) or words[:2] in (["builtin", "cd"], ["command", "cd"]):
            self.set_cwd("")
        elif words and words[0] == "cd":
            self.set_cwd(self.cd_target(words[1:]))

    def cd_target(self, args: List[str]) -> str:
        """Where cd lands, or "" when that is not certain (options, ~user, missing dir)."""
        if not args:
            return HOME
        if len(args) > 1 or args[0].startswith("-"):
            return ""
        target = self.literal(args[0])
        if target == UNKNOWN or re.match(r"^~[^/]", target):
            return ""
        target = re.sub(r"^~(?=/|$)", HOME, target)
        if not target.startswith("/"):
            if not self.cwd:
                return ""
            target = os.path.join(self.cwd, target)
        target = os.path.normpath(target)
        # cd to a directory that does not exist fails and leaves the cwd unchanged
        return target if os.path.isdir(target) else ""

    def set_cwd(self, cwd: str) -> None:
        self.cwd = cwd
        self.variables["PWD"] = cwd or UNKNOWN

    def resolve_targets(self, target: str) -> List[str]:
        """Every path the target can be: one per value of a for-loop variable."""
        loops = [n for n in (m.group(1) for m in VAR_REF.finditer(target)) if self.loop_values.get(n)]
        candidates = [target]
        for name in loops:
            candidates = [
                VAR_REF.sub(lambda m, v=v: v if m.group(1) == name else m.group(0), c)
                for c in candidates for v in self.loop_values[name]
            ]
        return [self.resolve_one(c) for c in candidates]

    def resolve_one(self, target: str) -> str:
        path = self.expand(target)
        if path.startswith(("/", "~", "$")):
            return path
        return os.path.join(self.cwd, path) if self.cwd else path


def functions_in(command: str) -> Dict[str, str]:
    return {m.group(1): m.group(2).strip() for m in FUNCTION.finditer(command)}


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
    unresolved = BARE_VAR.match(path)
    if unresolved and path.startswith("$"):
        # $VAR/x with VAR unknown: if VAR is empty this is /x
        rest = [p for p in path[unresolved.end():].split("/") if p and p != "."]
        if ".." in rest:
            return True
        # A known prefix missing from this environment: not empty, but not resolvable either
        return len(rest) <= 1 and unresolved.group(1) not in KNOWN_ENV_PREFIXES
    if not path.startswith("/"):
        return ".." in path.split("/")  # relative to an unknown working dir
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


def rm_problems(text: str, remote: bool, ctx: "Context") -> Iterator[str]:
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
            if any(is_dangerous_rm_target(c) for c in ctx.resolve_targets(t)):
                yield "rm -r on a top-level, home or system path, or an unresolvable target: " + t


HOST_FLAG = re.compile(r"(?:^|\s)(?:-h|--host|-S|-H)(?:\s+|=)['\"]?([^\s'\",;-][^\s'\",;]*)")
URL_HOST = re.compile(r"://(?:[^@/\s'\"]*@)?(\[[^\]]+\]|[^:/\s'\"?]+)")


def hosts_in(segment: str, ctx: "Context") -> List[str]:
    hosts = [m.group(1) for m in HOST_FLAG.finditer(segment)]
    hosts += [m.group(1).strip("[]") for m in URL_HOST.finditer(segment)]
    hosts += re.findall(r"\bPGHOST=['\"]?([^\s'\";]+)", segment)
    exported = ctx.variables.get("PGHOST")
    return hosts + ([exported] if exported else [])


SQL_CLIENT_WORDS = re.compile(r"\b(psql|mysql|mariadb|sqlcmd|sqlite3|pgrytass)\b")
# Connection target held in a variable: its host cannot be known here.
VARIABLE_TARGET = re.compile(
    r"(?:-d|--dbname|--url|-S|-h|--host)[\s=]+['\"]?\$|\$\{?(?:DATABASE_URL|DB_URL|DB_HOST|PG\w+)\b"
)
LOCAL_RUNNERS = {"psql", "mysql", "mariadb", "sqlcmd", "sqlite3", "docker", "dropdb"}


def resolve_alias(segment: str, ctx: "Context") -> Tuple[str, bool, Optional[str]]:
    """Expand a $VAR or function used as the command word.

    Returns (segment, aliased, problem). An alias that is not a single plain
    command (unknown value, several commands) is a problem: its target is unknown.
    """
    word = first_word(segment)
    var = re.fullmatch(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?", word)
    if var:
        value = ctx.variables.get(var.group(1), UNKNOWN)
        if value == UNKNOWN or re.search(r"[;&|\n`]|\$\(", value):
            return segment, True, "a command held in " + word
        return segment.replace(word, value, 1), True, None
    if word in ctx.functions:
        body = ctx.functions[word]
        if len(split_segments(body)) != 1:
            return segment, True, "shell function " + word + " running several commands"
        return segment.replace(word, body.rstrip(";").strip(), 1), True, None
    return segment, False, None


def drop_problems(segment: str, ctx: "Context", remote: bool) -> Iterator[str]:
    if not re.search(r"\bDROP\s+(DATABASE|SCHEMA)\b", segment, re.I):
        return
    segment, aliased, alias_problem = resolve_alias(segment, ctx)
    if alias_problem:
        yield "DROP DATABASE/SCHEMA through " + alias_problem
        return
    word = os.path.basename(first_word(ctx.expand(segment)))
    if word in TEXT_TOOLS:
        if aliased:
            yield "DROP DATABASE/SCHEMA through an alias of " + word
        return
    if remote:
        yield "DROP DATABASE/SCHEMA on a remote machine"
        return
    if word not in LOCAL_RUNNERS:
        yield "DROP DATABASE/SCHEMA through an unknown command: " + word
        return
    expanded = ctx.expand(segment)
    if VARIABLE_TARGET.search(expanded):
        yield "DROP DATABASE/SCHEMA against a connection target held in a variable"
        return
    hosts = hosts_in(expanded, ctx)
    for host in hosts:
        h = host.split(":")[0] if host.count(":") == 1 else host
        if h.startswith("/"):
            continue  # Unix socket directory
        if h not in LOCAL_HOSTS:
            yield "DROP DATABASE/SCHEMA against a non-local host: " + host
            return
    if hosts:
        return
    # No explicit host: the client uses its environment or the default local socket.
    pghost = os.environ.get("PGHOST", "")
    if pghost and pghost not in LOCAL_HOSTS and not pghost.startswith("/"):
        yield "DROP DATABASE/SCHEMA with PGHOST set to " + pghost
    elif os.environ.get("PGSERVICE") or re.search(r"\bservice=", expanded):
        yield "DROP DATABASE/SCHEMA through a PG service definition"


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


def heredoc_problems(heredocs: List[Tuple[str, str]], ctx: "Context", cwd: str, depth: int) -> List[str]:
    found: List[str] = []
    for header, body in heredocs:
        pipeline = next((pl for pl in split_segments(header, pipes=False) if "<<" in pl), header)
        shell, sql, remote, sql_stage = consumers(pipeline)
        shell = shell or first_word(pipeline) in SHELL_RUNNERS or remote
        if sql:
            found += list(drop_problems(sql_stage + " " + body.replace("\n", " "), ctx, remote))
        elif first_word(pipeline) in SQL_CLIENTS or SQL_CLIENT_WORDS.search(pipeline):
            found += list(drop_problems(pipeline + " " + body.replace("\n", " "), ctx, remote))
        if shell:
            found += [
                ("remote: " if remote else "") + p
                for p in problems(body, "" if remote else ctx.cwd, depth + 1, force_remote=remote)
            ]
    return found


def pipeline_problems(pipeline: str, ctx: "Context", force_remote: bool) -> List[str]:
    """Data piped into a shell or SQL client is checked as commands or SQL."""
    if len(split_segments(pipeline)) < 2:
        return []
    shell, sql, remote, sql_stage = consumers(pipeline)
    remote = remote or force_remote
    found: List[str] = []
    if shell:
        found += list(rm_problems(pipeline, remote, ctx))
    if sql:
        found += list(drop_problems(sql_stage + " " + pipeline, ctx, remote))
    return found


def problems(command: str, cwd: str, depth: int = 0, force_remote: bool = False) -> List[str]:
    text, heredocs = split_heredocs(command)
    ctx = Context(cwd, functions_in(text))
    found: List[str] = []
    for pipeline in split_segments(text, pipes=False):
        found += pipeline_problems(pipeline, ctx, force_remote)
        for segment in split_segments(pipeline):
            remote = force_remote or bool(REMOTE_MARKERS.search(segment))
            found += list(rm_problems(segment, remote, ctx))
            found += list(drop_problems(segment, ctx, remote))
            found += list(push_problems(segment, cwd))
            ctx.observe(segment)
    if depth < 3:
        found += heredoc_problems(heredocs, ctx, cwd, depth)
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
