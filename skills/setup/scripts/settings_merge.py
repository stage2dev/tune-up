#!/usr/bin/env python3
"""Merge into Claude Code's settings.json only: env flags, the default model, and the fixed
tune-up permissions block (drop_plugin, only for tune-up's preparation: takes one id out of
enabledPlugins, with the same safe write).

Usage: settings_merge.py [--set-env KEY=VALUE ...] [--set-model opus] [--permissions [--no-merge-deny]]
                         [--default-mode-auto] [--path FILE]
At least one of --set-env / --set-model / --permissions / --default-mode-auto is required. The only model the plugin
ever writes is "opus". Default --path: ~/.claude/settings.json (for the project: <repo>/.claude/settings.json).
--permissions appends only the missing deny/ask entries below; an entry already in allow, ask or deny
is skipped (for a project .claude/settings.json also when it is in settings.local.json or the user
settings, read only; Bash(x:*) counts as Bash(x *)). --default-mode-auto sets defaultMode "auto" only
when absent and only in the user settings file (Claude Code ignores auto from project files);
bypassPermissions is never written.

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


def user_settings_paths():
    """Realpaths that count as the user settings file ($CLAUDE_CONFIG_DIR first, then ~/.claude)."""
    dirs = [os.environ.get("CLAUDE_CONFIG_DIR"), "~/.claude"]
    return [os.path.realpath(os.path.join(os.path.expanduser(d), "settings.json")) for d in dirs if d]


def perm_object(path, data):
    perms = data.get("permissions", {})
    if not isinstance(perms, dict):
        raise MergeError("%s: \"permissions\" is not an object; nothing written" % path)
    for key in ("allow", "ask", "deny"):
        if not isinstance(perms.get(key, []), list):
            raise MergeError("%s: \"permissions.%s\" is not a list; nothing written" % (path, key))
    return perms


def norm_rule(rule):
    # the legacy form Bash(x:*) means the same as Bash(x *)
    return rule[:-3] + " *)" if isinstance(rule, str) and rule.endswith(":*)") else rule


def scopes_for(path, perms):
    """[(scope, permissions)] that decide skips. A project <repo>/.claude/settings.json also reads (never
    writes) its settings.local.json and the user settings; the user file reads only itself."""
    users = user_settings_paths()
    if path in users:
        return [("user", perms)]
    out = [("project", perms)]
    if os.path.basename(path) == "settings.json" and os.path.basename(os.path.dirname(path)) == ".claude":
        for scope, other in (("local", os.path.join(os.path.dirname(path), "settings.local.json")), ("user", users[0])):
            out.append((scope, perm_object(other, load(other)[0])))
    return out


def plan_rules(path, perms, merge_deny=True):
    """(rules to append per list, skipped). Appends only; never removes."""
    seen = [(scope, k, {norm_rule(r) for r in p.get(k, [])}) for scope, p in scopes_for(path, perms)
            for k in ("allow", "ask", "deny")]
    added, skipped = {"deny": [], "ask": []}, []
    for where, rules in (("deny", PERM_DENY), ("ask", PERM_ASK)):
        for rule in rules:
            if where == "deny" and rule == PERM_MERGE_DENY and not merge_deny:
                continue
            found = ["%s:%s" % (scope, k) for scope, k, have in seen if norm_rule(rule) in have]
            if found:
                skipped.append({"rule": rule, "found_in": found})
            else:
                added[where].append(rule)
    return added, skipped


def merge(path, wanted, model=None, permissions=False, merge_deny=True, mode_auto=False):
    path = os.path.realpath(os.path.expanduser(path))
    if mode_auto and path not in user_settings_paths():
        raise MergeError("%s: auto only takes effect from user settings (%s); nothing written"
                         % (path, user_settings_paths()[0]))
    data, st = load(path)
    if model is not None and not isinstance(data.get("model", ""), str):
        raise MergeError("%s: \"model\" is not a string; nothing written" % path)
    perms = perm_object(path, data) if permissions or mode_auto else {}
    new_perms, perm_report = dict(perms), {}
    if permissions:
        added, skipped = plan_rules(path, perms, merge_deny)
        perm_report.update(added=added, skipped=skipped)
        for where in ("deny", "ask"):
            if added[where]:
                new_perms[where] = list(perms.get(where, [])) + added[where]
    if mode_auto:
        mode = perms.get("defaultMode")
        perm_report["defaultMode"] = {"before": mode, "after": PERM_MODE if mode is None else mode, "changed": mode is None}
        if mode is None:
            new_perms["defaultMode"] = PERM_MODE
        else:
            perm_report["defaultMode"]["note"] = "kept"
    assert new_perms.get("defaultMode") in (PERM_MODE, perms.get("defaultMode"))
    perm_changed = new_perms != perms
    env = dict(data.get("env", {}))
    changed = {k: {"before": env.get(k), "after": v} for k, v in wanted.items() if env.get(k) != v}
    result = {"path": path, "changed": changed, "unchanged": sorted(k for k in wanted if k not in changed)}
    model_changed = model is not None and data.get("model") != model
    if model is not None:
        result["model"] = {"before": data.get("model"), "after": model, "changed": model_changed}
    if permissions or mode_auto:
        result["permissions"] = perm_report
    if not changed and not model_changed and not perm_changed:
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
    if perm_changed:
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
    ap.add_argument("--permissions", action="store_true", help="append the fixed tune-up deny/ask rules (no mode)")
    ap.add_argument("--default-mode-auto", action="store_true", help="permissions.defaultMode auto when absent; user settings file only")
    ap.add_argument("--no-merge-deny", action="store_true", help="with --permissions: leave out the deny of gh pr merge (claude_may_merge true)")
    ap.add_argument("--path", default="~/.claude/settings.json", help="settings file (default ~/.claude/settings.json)")
    args = ap.parse_args(argv)
    if not (args.set_env or args.set_model or args.permissions or args.default_mode_auto):
        ap.error("at least one of --set-env / --set-model / --permissions / --default-mode-auto is required")
    if args.no_merge_deny and not args.permissions:
        ap.error("--no-merge-deny needs --permissions")
    try:
        print(json.dumps(merge(args.path, parse_pairs(args.set_env), args.set_model, args.permissions,
                                    not args.no_merge_deny, args.default_mode_auto)))
    except (MergeError, OSError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
