#!/usr/bin/env python3
"""Merge into Claude Code's settings.json only: env flags, the default model, and the fixed
tune-up permissions block (drop_plugin, only for tune-up's preparation: takes one id out of
enabledPlugins, with the same safe write).

Usage: settings_merge.py [--set-env KEY=VALUE ...] [--set-model opus] [--permissions [--no-merge-deny]] [--path FILE]
At least one of --set-env / --set-model / --permissions is required. The only model the plugin
ever writes is "opus". Default --path: ~/.claude/settings.json (for the project: <repo>/.claude/settings.json).
--permissions appends only the missing deny/ask entries below (an entry already in allow, ask or
deny is skipped) and sets defaultMode "auto" only when absent; it never writes bypassPermissions.

Steps:
  * read the file; invalid JSON (or not an object, or "env" not an object) -> stop, write nothing;
  * refuse any key whose name looks like a secret (KEY, TOKEN, SECRET, PASSWORD):
    secrets never go through this script;
  * values already equal -> write nothing;
  * only with --set-model: a top-level "model" that is not a string -> stop, write nothing;
  * backup <file>.bak-tune-up-<YYYYMMDD-HHMMSS> (never replaces an older backup);
  * set only the requested env keys, the top-level "model" and/or the missing permissions entries, keep every other key as it was;
  * write a temporary file in the same folder, then os.replace (atomic);
    if the file changed on disk since it was read, stop before replacing;
  * read it back and check it equals the expected object.

Python 3.9, stdlib only. Output on stdout is one JSON object; errors go to stderr
as "error: ..." with exit code 1.
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time

KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
SECRET_RE = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.I)
BACKUP_SUFFIX = ".bak-tune-up-"
PERM_MODE = "auto"
PERM_DENY = ("Read(.env*)", "Bash(gh pr merge *)", "Bash(supabase db reset *)")
PERM_MERGE_DENY = "Bash(gh pr merge *)"
PERM_ASK = ("Bash(git reset --hard *)", "Bash(git clean *)", "Bash(git branch -D *)",
            "mcp__supabase__apply_migration", "mcp__supabase__delete_branch")
# rm -rf and force push stay with the Bash hook: a settings ask rule would fire even where the hook frees the path.
assert "bypassPermissions" not in (PERM_MODE,) + PERM_DENY + PERM_ASK


class MergeError(Exception):
    pass


def parse_pairs(pairs):
    out = {}
    for pair in pairs:
        if "=" not in pair:
            raise MergeError("expected KEY=VALUE, got %r" % pair)
        key, value = pair.split("=", 1)
        if not KEY_RE.match(key):
            raise MergeError("invalid env name: %r" % key)
        if SECRET_RE.search(key):
            raise MergeError("refusing %s: looks like a secret; secrets never go in settings.json" % key)
        out[key] = value
    return out


def load(path):
    """(data, stat) of the file; ({}, None) when it does not exist."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
            st = os.fstat(fh.fileno())
    except FileNotFoundError:
        return {}, None
    try:
        data = json.loads(text)
    except ValueError as e:
        raise MergeError("%s is not valid JSON (%s); nothing written" % (path, e))
    if not isinstance(data, dict):
        raise MergeError("%s is not a JSON object; nothing written" % path)
    if not isinstance(data.get("env", {}), dict):
        raise MergeError("%s: \"env\" is not an object; nothing written" % path)
    return data, st


def backup(path):
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dest = path + BACKUP_SUFFIX + stamp
    n = 1
    while os.path.lexists(dest):
        dest = "%s%s%s-%d" % (path, BACKUP_SUFFIX, stamp, n)
        n += 1
    shutil.copy2(path, dest)
    return dest


def same_file_state(path, st):
    try:
        now = os.stat(path)
    except FileNotFoundError:
        return st is None
    return st is not None and (now.st_mtime_ns, now.st_size, now.st_ino) == (st.st_mtime_ns, st.st_size, st.st_ino)


def write_atomic(path, data, st):
    folder = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(prefix=".settings-tune-up-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, (st.st_mode & 0o777) if st is not None else 0o600)
        if not same_file_state(path, st):
            raise MergeError("%s changed on disk while merging; nothing written, run again" % path)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def plan_permissions(path, data, merge_deny=True):
    """(new permissions object or None when nothing changes, report). Appends only; never removes."""
    perms = data.get("permissions", {})
    if not isinstance(perms, dict):
        raise MergeError("%s: \"permissions\" is not an object; nothing written" % path)
    for key in ("allow", "ask", "deny"):
        if not isinstance(perms.get(key, []), list):
            raise MergeError("%s: \"permissions.%s\" is not a list; nothing written" % (path, key))
    added, skipped = {"deny": [], "ask": []}, []
    for where, rules in (("deny", PERM_DENY), ("ask", PERM_ASK)):
        for rule in rules:
            if where == "deny" and rule == PERM_MERGE_DENY and not merge_deny:
                continue
            found = [k for k in ("allow", "ask", "deny") if rule in perms.get(k, [])]
            if found:
                skipped.append({"rule": rule, "found_in": found})
            else:
                added[where].append(rule)
    mode = perms.get("defaultMode")
    report = {"added": added, "skipped": skipped,
              "defaultMode": {"before": mode, "after": PERM_MODE if mode is None else mode, "changed": mode is None}}
    if mode is not None:
        report["defaultMode"]["note"] = "kept"
    if not added["deny"] and not added["ask"] and mode is not None:
        return None, report
    new = dict(perms)
    for where in ("deny", "ask"):
        if added[where]:
            new[where] = list(perms.get(where, [])) + added[where]
    if mode is None:
        new["defaultMode"] = PERM_MODE
    assert new.get("defaultMode") != "bypassPermissions" or mode == "bypassPermissions"
    return new, report


def merge(path, wanted, model=None, permissions=False, merge_deny=True):
    path = os.path.realpath(os.path.expanduser(path))
    data, st = load(path)
    if model is not None and not isinstance(data.get("model", ""), str):
        raise MergeError("%s: \"model\" is not a string; nothing written" % path)
    new_perms = None
    if permissions:
        new_perms, perm_report = plan_permissions(path, data, merge_deny)
    env = dict(data.get("env", {}))
    changed = {k: {"before": env.get(k), "after": v} for k, v in wanted.items() if env.get(k) != v}
    result = {"path": path, "changed": changed, "unchanged": sorted(k for k in wanted if k not in changed)}
    model_changed = model is not None and data.get("model") != model
    if model is not None:
        result["model"] = {"before": data.get("model"), "after": model, "changed": model_changed}
    if permissions:
        result["permissions"] = perm_report
    if not changed and not model_changed and new_perms is None:
        result["written"] = False
        return result
    if st is not None:
        result["backup"] = backup(path)
    else:
        os.makedirs(os.path.dirname(path), exist_ok=True)
    expected = dict(data)
    if changed:
        env.update(wanted)
        expected["env"] = env
    if model_changed:
        expected["model"] = model
    if new_perms is not None:
        expected["permissions"] = new_perms
    write_atomic(path, expected, st)
    with open(path, encoding="utf-8") as fh:
        if json.load(fh) != expected:
            raise MergeError("read-back check failed for %s; restore %s" % (path, result.get("backup", "it")))
    result["written"] = True
    return result


def drop_plugin(path, plugin):
    """Take one id out of enabledPlugins (backup, atomic, read back). False when it is not there."""
    path = os.path.realpath(os.path.expanduser(path))
    data, st = load(path)
    enabled = data.get("enabledPlugins")
    if not isinstance(enabled, dict) or plugin not in enabled:
        return False
    expected = dict(data, enabledPlugins={k: v for k, v in enabled.items() if k != plugin})
    bak = backup(path)
    write_atomic(path, expected, st)
    with open(path, encoding="utf-8") as fh:
        if json.load(fh) != expected:
            raise MergeError("read-back check failed for %s; restore %s" % (path, bak))
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description="Set env keys, the default model (opus only) and/or the tune-up permissions block in Claude Code settings.json (no secrets).")
    ap.add_argument("--set-env", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--set-model", choices=("opus",), help="default session model; only opus is allowed")
    ap.add_argument("--permissions", action="store_true", help="append the fixed tune-up deny/ask rules; defaultMode auto only when absent")
    ap.add_argument("--no-merge-deny", action="store_true", help="with --permissions: leave out the deny of gh pr merge (claude_may_merge true)")
    ap.add_argument("--path", default="~/.claude/settings.json", help="settings file (default ~/.claude/settings.json)")
    args = ap.parse_args(argv)
    if not args.set_env and not args.set_model and not args.permissions:
        ap.error("at least one of --set-env / --set-model / --permissions is required")
    if args.no_merge_deny and not args.permissions:
        ap.error("--no-merge-deny needs --permissions")
    try:
        print(json.dumps(merge(args.path, parse_pairs(args.set_env), args.set_model, args.permissions, not args.no_merge_deny)))
    except (MergeError, OSError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
