"""Shell tokenizer, PR integration train guard, and release-command classifier for `rule0.guard`.

Pure Python standard library; depends only on `rule0.config`.
"""

from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
from typing import Dict, List, Optional, Sequence, Set, Tuple

from rule0.config import ProjectConfig, load_config

_CONSOLIDATION_BRANCH_RE = re.compile(r"(?:^|/)(?:integrate|batch|consolidate|dependabot)", re.IGNORECASE)

_GH_PR_MERGE_VALUE_FLAGS: frozenset[str] = frozenset(
    {
        "-R",
        "--repo",
        "-t",
        "--subject",
        "-b",
        "--body",
        "-F",
        "--body-file",
        "-A",
        "--author-email",
        "--match-head-commit",
    }
)
_GH_PR_CLOSE_VALUE_FLAGS: frozenset[str] = frozenset({"-R", "--repo", "-c", "--comment"})
_GIT_GLOBAL_VALUE_FLAGS: frozenset[str] = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace"})
_GIT_MERGE_VALUE_FLAGS: frozenset[str] = frozenset(
    {"-m", "-F", "--file", "-s", "--strategy", "-X", "--strategy-option", "-S"}
)
_SHELL_LEADING_KEYWORDS: frozenset[str] = frozenset({"do", "then", "else", "elif", "command", "env"})
_CHECKOUT_PATHSPEC_FLAGS: frozenset[str] = frozenset({"-p", "--patch", "--ours", "--theirs", "-m", "--merge"})
_WIN_DRIVE_PREFIX_RE = re.compile(r"^[A-Za-z]:[/\\]")


def _tokenize_shell_segment(seg: str) -> List[str]:
    tokens: List[str] = []
    cur: List[str] = []
    has_tok = False
    in_single = False
    in_double = False
    i = 0
    m = len(seg)
    while i < m:
        ch = seg[i]
        if in_single:
            if ch == "'":
                in_single = False
            else:
                cur.append(ch)
            i += 1
            continue
        if in_double:
            if ch == "\\" and i + 1 < m and seg[i + 1] == '"':
                cur.append('"')
                i += 2
                continue
            if ch == '"':
                in_double = False
                i += 1
                continue
            cur.append(ch)
            i += 1
            continue
        if ch.isspace():
            if has_tok:
                tokens.append("".join(cur))
                cur = []
                has_tok = False
            i += 1
            continue
        if ch == "'":
            in_single = True
            has_tok = True
            i += 1
            continue
        if ch == '"':
            in_double = True
            has_tok = True
            i += 1
            continue
        if ch == "\\" and i + 1 < m and seg[i + 1] in ('"', "'", " "):
            cur.append(seg[i + 1])
            has_tok = True
            i += 2
            continue
        cur.append(ch)
        has_tok = True
        i += 1
    if has_tok:
        tokens.append("".join(cur))
    return tokens


def _split_shell_commands(cmd_line: str) -> List[List[str]]:
    segments: List[str] = []
    cur: List[str] = []
    in_single = False
    in_double = False
    i = 0
    m = len(cmd_line)
    while i < m:
        ch = cmd_line[i]
        if in_single:
            cur.append(ch)
            if ch == "'":
                in_single = False
            i += 1
            continue
        if in_double:
            if ch == "\\" and i + 1 < m and cmd_line[i + 1] == '"':
                cur.append('\\"')
                i += 2
                continue
            cur.append(ch)
            if ch == '"':
                in_double = False
            i += 1
            continue
        if ch == "'":
            in_single = True
            cur.append(ch)
            i += 1
            continue
        if ch == '"':
            in_double = True
            cur.append(ch)
            i += 1
            continue
        if ch in (";", "\n", "|"):
            segments.append("".join(cur))
            cur = []
            if ch == "|" and i + 1 < m and cmd_line[i + 1] == "|":
                i += 2
            else:
                i += 1
            continue
        if ch == "&" and i + 1 < m and cmd_line[i + 1] == "&":
            segments.append("".join(cur))
            cur = []
            i += 2
            continue
        cur.append(ch)
        i += 1
    if cur:
        segments.append("".join(cur))

    out: List[List[str]] = []
    for seg in segments:
        toks = _tokenize_shell_segment(seg)
        while toks and (toks[0] in _SHELL_LEADING_KEYWORDS or toks[0] == "&" or ("=" in toks[0] and not toks[0].startswith("-"))):
            toks = toks[1:]
        if toks:
            out.append(toks)
    return out


def _exe_stem(raw_token: str) -> str:
    cleaned = raw_token.strip().strip("\"'")
    base = re.split(r"[/\\]", cleaned)[-1].lower()
    return base[:-4] if base.endswith(".exe") else base


def _parse_gh_pr_subcmd(tokens: Sequence[str]) -> Optional[Tuple[str, List[str]]]:
    """Return ``(pr_subcmd, pr_args)`` for ``gh [<global flags>] pr <subcmd> ...``, or ``None``."""
    gh_idx = 1
    while gh_idx < len(tokens):
        gtok = tokens[gh_idx]
        if gtok in ("-R", "--repo", "--hostname") and gh_idx + 1 < len(tokens):
            gh_idx += 2
            continue
        if gtok.startswith("-"):
            gh_idx += 1
            continue
        break
    if gh_idx + 1 >= len(tokens) or tokens[gh_idx] != "pr":
        return None
    return tokens[gh_idx + 1], list(tokens[gh_idx + 2 :])


def _resolve_cmd_dir(base_dir: Path, raw_arg: str) -> Path:
    if _WIN_DRIVE_PREFIX_RE.match(raw_arg) or raw_arg.startswith(("/", "\\")):
        cand = Path(raw_arg)
    else:
        cand = base_dir / raw_arg
    return cand.resolve() if cand.exists() else Path(os.path.abspath(str(cand)))


def _extract_first_positional(args_seq: Sequence[str], value_flags: frozenset[str]) -> Optional[str]:
    i = 0
    while i < len(args_seq):
        tok = args_seq[i]
        if tok == "--":
            return args_seq[i + 1] if i + 1 < len(args_seq) else None
        if tok in value_flags:
            i += 2
            continue
        if tok.startswith("-"):
            i += 1
            continue
        return tok
    return None


def resolve_git_branch(worktree_dir: Path) -> str:
    """Return the active Git branch name for ``worktree_dir``, or empty string."""
    if not worktree_dir.exists():
        return ""
    try:
        proc = subprocess.run(
            ["git", "-C", str(worktree_dir), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5.0,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return proc.stdout.strip() if proc.returncode == 0 else ""


def resolve_upstream_default_ref(
    worktree_dir: Path,
    default_branch: Optional[str] = None,
) -> str:
    """Resolve the upstream default branch (`default_branch`, `origin/HEAD`, `origin/main`, `origin/master`)."""
    candidates: List[str] = []
    if default_branch and default_branch.strip():
        clean = default_branch.strip().removeprefix("origin/").removeprefix("refs/heads/").strip()
        if clean:
            candidates.append(f"origin/{clean}")
    try:
        sym = subprocess.run(
            ["git", "-C", str(worktree_dir), "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5.0,
        )
        if sym.returncode == 0 and sym.stdout.strip().startswith("origin/"):
            ref = sym.stdout.strip()
            if ref not in candidates:
                candidates.append(ref)
    except (OSError, subprocess.TimeoutExpired):
        pass  # rule0-ok: fall back to configured/conventional upstream refs on hook timeout
    for fallback in ("origin/main", "origin/master"):
        if fallback not in candidates:
            candidates.append(fallback)
    for cand in candidates:
        try:
            chk = subprocess.run(
                ["git", "-C", str(worktree_dir), "rev-parse", "--verify", cand],
                capture_output=True,
                text=True,
                check=False,
                timeout=5.0,
            )
            if chk.returncode == 0:
                return cand
        except (OSError, subprocess.TimeoutExpired):
            continue
    return candidates[0]


def branch_not_yet_landed_on_main(
    worktree_dir: Path,
    branch_name: str,
    *,
    default_branch: Optional[str] = None,
) -> bool:
    """Return True when ``HEAD`` in ``worktree_dir`` is not yet an ancestor of the upstream default branch."""
    if not worktree_dir.exists():
        return True
    upstream_ref = resolve_upstream_default_ref(worktree_dir, default_branch=default_branch)
    try:
        proc = subprocess.run(
            ["git", "-C", str(worktree_dir), "merge-base", "--is-ancestor", "HEAD", upstream_ref],
            capture_output=True,
            text=True,
            check=False,
            timeout=5.0,
        )
    except (OSError, subprocess.TimeoutExpired):
        return bool(branch_name)
    if proc.returncode == 0:
        return False
    return bool(branch_name)


def _parse_git_prefix(tokens: Sequence[str], base_dir: Path) -> Tuple[Path, Optional[str], Sequence[str]]:
    seg_dir = base_dir
    idx = 1
    while idx < len(tokens):
        tok = tokens[idx]
        if tok == "-C" and idx + 1 < len(tokens):
            seg_dir = _resolve_cmd_dir(seg_dir, tokens[idx + 1])
            idx += 2
            continue
        if tok in _GIT_GLOBAL_VALUE_FLAGS and idx + 1 < len(tokens):
            idx += 2
            continue
        if tok.startswith("-"):
            idx += 1
            continue
        break
    if idx >= len(tokens):
        return seg_dir, None, ()
    return seg_dir, tokens[idx], tokens[idx + 1 :]


def _is_ff_only_git_merge(sub_args: Sequence[str]) -> bool:
    has_ff_only = False
    i = 0
    while i < len(sub_args):
        arg = sub_args[i]
        if arg == "--":
            break
        if arg in _GIT_MERGE_VALUE_FLAGS:
            i += 2
            continue
        if arg == "--ff-only":
            has_ff_only = True
        elif arg in ("--no-ff", "--ff", "--squash") or arg.startswith("--squash="):
            return False
        i += 1
    return has_ff_only


def check_pr_integration_command_guard(
    cmd_line: str,
    worktree_dir: Path,
    *,
    enforce_pr_integration: bool = True,
    enforce_dependabot_gate: bool = True,
    default_branch: Optional[str] = None,
) -> Optional[str]:
    """Enforce mechanical `--no-ff` integration train & Dependabot-first PR close invariants."""
    if not enforce_pr_integration and not enforce_dependabot_gate:
        return None
    base_dir = Path(os.path.abspath(str(worktree_dir)))
    if base_dir.exists():
        base_dir = base_dir.resolve()
    inline_branches: Dict[Path, str] = {}
    created_inline: Set[Path] = set()

    cur_dir = base_dir
    for tokens in _split_shell_commands(cmd_line):
        next_dir = _advance_shell_cwd(tokens, cur_dir)
        if next_dir is not None:
            cur_dir = next_dir
            continue
        exe = _exe_stem(tokens[0])
        if exe == "git":
            seg_dir, subcmd, sub_args = _parse_git_prefix(tokens, cur_dir)
            if subcmd is None:
                continue
            if subcmd == "worktree" and sub_args and sub_args[0] == "add":
                wt_args = sub_args[1:]
                wt_branch: Optional[str] = None
                for j, arg in enumerate(wt_args):
                    if arg in ("-b", "-B") and j + 1 < len(wt_args):
                        wt_branch = wt_args[j + 1]
                        break
                wt_pos = _extract_first_positional(wt_args, frozenset({"-b", "-B"}))
                if wt_branch and wt_pos:
                    wt_dir = _resolve_cmd_dir(seg_dir, wt_pos)
                    inline_branches[wt_dir] = wt_branch
                    created_inline.add(wt_dir)
                continue
            if subcmd in ("checkout", "switch"):
                create_flags = ("-b", "-B") if subcmd == "checkout" else ("-c", "-C")
                target_br: Optional[str] = None
                for j, arg in enumerate(sub_args):
                    if arg in create_flags and j + 1 < len(sub_args):
                        target_br = sub_args[j + 1]
                        created_inline.add(seg_dir)
                        break
                if target_br is None:
                    if "--" in sub_args or any(a in _CHECKOUT_PATHSPEC_FLAGS for a in sub_args):
                        continue
                    target_br = _extract_first_positional(sub_args, frozenset())
                if target_br:
                    inline_branches[seg_dir] = target_br
                continue
            if enforce_pr_integration and subcmd == "merge" and any(
                a == "--squash" or a.startswith("--squash=") for a in sub_args
            ):
                eff_br = inline_branches.get(seg_dir) or resolve_git_branch(seg_dir)
                if eff_br.startswith(("integrate/", "batch/")):
                    return (
                        f"[PR Integration Gate] Never run `git merge --squash` into `{eff_br}`: "
                        "squashing rewrites constituent PR commit SHAs so GitHub will not auto-mark "
                        "them as Merged. Use `git merge --no-ff` instead."
                    )
            continue

        if exe == "gh":
            parsed_gh = _parse_gh_pr_subcmd(tokens)
            if parsed_gh is None:
                continue
            pr_subcmd, pr_args = parsed_gh
            eff_br = inline_branches.get(cur_dir) or resolve_git_branch(cur_dir)

            if enforce_pr_integration and pr_subcmd == "merge":
                has_squash = False
                k = 0
                while k < len(pr_args):
                    atok = pr_args[k]
                    if atok == "--":
                        break
                    if atok in _GH_PR_MERGE_VALUE_FLAGS:
                        k += 2
                        continue
                    if atok == "--squash" or atok.startswith("--squash="):
                        has_squash = True
                        break
                    if atok.startswith("-") and not atok.startswith("--") and "s" in atok[1:]:
                        has_squash = True
                        break
                    k += 1
                if has_squash:
                    pr_target = _extract_first_positional(pr_args, _GH_PR_MERGE_VALUE_FLAGS)
                    targets_train = (
                        pr_target is not None and pr_target.startswith(("integrate/", "batch/"))
                    ) or (pr_target is None and eff_br.startswith(("integrate/", "batch/")))
                    if targets_train:
                        label = pr_target or eff_br
                        return (
                            f"[PR Integration Gate] Never `--squash` integration train PR `{label}`. "
                            "Promote via `git push origin HEAD:main` or `gh pr merge --merge`."
                        )

            elif enforce_dependabot_gate and pr_subcmd == "close":
                close_target = _extract_first_positional(pr_args, _GH_PR_CLOSE_VALUE_FLAGS)
                if _CONSOLIDATION_BRANCH_RE.search(eff_br) and close_target != eff_br:
                    if cur_dir in created_inline or branch_not_yet_landed_on_main(
                        cur_dir, eff_br, default_branch=default_branch
                    ):
                        upstream_ref = resolve_upstream_default_ref(cur_dir, default_branch=default_branch)
                        return (
                            f"[Dependabot Consolidation Gate] Do not run `gh pr close` while `{eff_br}` "
                            f"has not yet landed on `{upstream_ref}`. Merge into the default branch first so Dependabot "
                            "auto-closes superseded PRs without muting future version alerts."
                        )
    return None


_GIT_COMMIT_LONG_VALUE_FLAGS: frozenset[str] = frozenset(
    {
        "--message",
        "--file",
        "--reuse-message",
        "--reedit-message",
        "--fixup",
        "--squash",
        "--author",
        "--date",
        "--cleanup",
        "--gpg-sign",
        "--template",
        "--untracked-files",
        "--pathspec-from-file",
    }
)
_GIT_COMMIT_SHORT_VALUE_CHARS: frozenset[str] = frozenset({"m", "F", "C", "c", "S", "t", "u"})


def _advance_shell_cwd(tokens: Sequence[str], cur_dir: Path) -> Optional[Path]:
    exe = _exe_stem(tokens[0])
    if exe not in ("cd", "pushd"):
        return None
    i = 1
    while i < len(tokens):
        tok = tokens[i]
        if tok == "--":
            i += 1
            break
        if tok in ("-L", "-P", "-e", "-@"):
            i += 1
            continue
        break
    if i >= len(tokens):
        return None
    target = tokens[i].strip()
    if not target or target == "-" or target == "~" or target.startswith("~/"):
        return None
    return _resolve_cmd_dir(cur_dir, target)


def _git_commit_uses_all_flag(sub_args: Sequence[str]) -> bool:
    i = 0
    while i < len(sub_args):
        tok = sub_args[i]
        if tok == "--":
            return False
        if tok == "--all":
            return True
        if tok in _GIT_COMMIT_LONG_VALUE_FLAGS:
            i += 2
            continue
        if tok.startswith("--"):
            i += 1
            continue
        if tok.startswith("-") and len(tok) > 1:
            chars = tok[1:]
            for idx, ch in enumerate(chars):
                if ch == "a":
                    return True
                if ch in _GIT_COMMIT_SHORT_VALUE_CHARS:
                    if idx == len(chars) - 1:
                        i += 1
                    break
            i += 1
            continue
        i += 1
    return False


def classify_diff_guard_mode(cmd_line: str, cmd_worktree: Path) -> Optional[str]:
    """Return ``'staged'``, ``'working_tree'``, or ``None`` for a shell command line.

    Standalone ``git [-C <dir>] commit`` runs against the staged index (matching Git's
    ``pre-commit`` hook), whereas ``git commit -a``, ``git add ... && git commit``,
    ``git push``, non-``--ff-only`` ``git merge``, and ``gh pr create/merge`` inspect
    the working tree.
    """
    saw_commit = False
    saw_add_before_commit = False
    saw_commit_all = False
    saw_working_tree_release = False
    saw_git_add = False
    cur_dir = cmd_worktree
    for tokens in _split_shell_commands(cmd_line):
        next_dir = _advance_shell_cwd(tokens, cur_dir)
        if next_dir is not None:
            cur_dir = next_dir
            continue
        exe = _exe_stem(tokens[0])
        if exe == "git":
            _seg_dir, subcmd, sub_args = _parse_git_prefix(tokens, cur_dir)
            if subcmd == "add":
                saw_git_add = True
            elif subcmd == "commit":
                saw_commit = True
                if saw_git_add:
                    saw_add_before_commit = True
                if _git_commit_uses_all_flag(sub_args):
                    saw_commit_all = True
            elif subcmd == "push":
                saw_working_tree_release = True
            elif subcmd == "merge" and not _is_ff_only_git_merge(sub_args):
                saw_working_tree_release = True
        elif exe == "gh":
            parsed_gh = _parse_gh_pr_subcmd(tokens)
            if parsed_gh is not None and parsed_gh[0] in ("merge", "create"):
                saw_working_tree_release = True
    if saw_working_tree_release or saw_commit_all or saw_add_before_commit:
        return "working_tree"
    if saw_commit:
        return "staged"
    return None


def _is_git_repo_root(cand: Path) -> bool:
    return cand.is_dir() and ((cand / ".git").exists() or (cand / "AGENTS.md").is_file())


def classify_release_cmd(
    cmd_line: str,
    cmd_worktree: Path,
    fallback_root: Path,
    *,
    config: Optional[ProjectConfig] = None,
) -> Tuple[bool, bool, Path]:
    """Classify a shell command into ``(is_mutating_release, force_full_sweep, audit_root)``."""
    cfg = config if config is not None else load_config(fallback_root)
    is_mutating = False
    force_full = False
    for pat in cfg.rule0.mutating_release_patterns:
        if re.search(pat, cmd_line, re.IGNORECASE):
            is_mutating = True
    for pat in cfg.rule0.full_sweep_patterns:
        if re.search(pat, cmd_line, re.IGNORECASE):
            is_mutating = True
            force_full = True

    audit_root = cmd_worktree if _is_git_repo_root(cmd_worktree) else fallback_root
    locked_root = False
    cur_dir = cmd_worktree
    for tokens in _split_shell_commands(cmd_line):
        next_dir = _advance_shell_cwd(tokens, cur_dir)
        if next_dir is not None:
            cur_dir = next_dir
            if _is_git_repo_root(cur_dir) and not locked_root:
                audit_root = cur_dir
            continue
        exe = _exe_stem(tokens[0])
        if exe == "git":
            seg_dir, subcmd, sub_args = _parse_git_prefix(tokens, cur_dir)
            is_ff_merge = subcmd == "merge" and _is_ff_only_git_merge(sub_args)
            if _is_git_repo_root(seg_dir) and not is_ff_merge and not locked_root:
                audit_root = seg_dir
            if subcmd == "commit":
                is_mutating = True
                if _is_git_repo_root(seg_dir):
                    audit_root = seg_dir
                    locked_root = True
            elif subcmd == "push":
                is_mutating = True
                force_full = True
                if _is_git_repo_root(seg_dir):
                    audit_root = seg_dir
                    locked_root = True
            elif subcmd == "merge":
                is_mutating = True
                if not is_ff_merge:
                    force_full = True
                if _is_git_repo_root(seg_dir):
                    audit_root = seg_dir
                    locked_root = True
            elif subcmd == "rebase":
                rebase_targets = {"main", "master"}
                if cfg.worktree.default_branch:
                    clean_default = (
                        cfg.worktree.default_branch.removeprefix("origin/").removeprefix("refs/heads/").strip()
                    )
                    if clean_default:
                        rebase_targets.add(clean_default)
                if any(a == t or a.endswith(f"/{t}") for a in sub_args for t in rebase_targets):
                    is_mutating = True
                    force_full = True
                    if _is_git_repo_root(seg_dir):
                        audit_root = seg_dir
                        locked_root = True
        elif exe == "gh":
            parsed_gh = _parse_gh_pr_subcmd(tokens)
            if parsed_gh is not None and parsed_gh[0] in ("merge", "create"):
                is_mutating = True
                if parsed_gh[0] == "merge":
                    force_full = True

    return is_mutating, force_full, audit_root
