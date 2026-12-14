import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings_merge  # noqa: E402

FLAG = "CLAUDE_CODE_ENABLE_FUNCTION_HOOKS=1"


class SettingsMergeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = os.path.join(self.tmp, "settings.json")
        # never the real user settings: HOME and CLAUDE_CONFIG_DIR point inside the temp dir
        self.home = os.path.join(self.tmp, "home")
        self.cfg = os.path.join(self.tmp, "cfg")
        env = mock.patch.dict(os.environ, {"HOME": self.home, "CLAUDE_CONFIG_DIR": self.cfg})
        env.start()
        self.addCleanup(env.stop)

    def write(self, text):
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def read(self):
        with open(self.path, encoding="utf-8") as fh:
            return fh.read()

    def run_cli(self, *pairs, extra=()):
        argv = list(extra)
        for p in pairs:
            argv += ["--set-env", p]
        so, se = io.StringIO(), io.StringIO()
        with redirect_stdout(so), redirect_stderr(se):
            code = settings_merge.main(argv + ["--path", self.path])
        return code, so.getvalue(), se.getvalue()

    def backups(self):
        return sorted(f for f in os.listdir(self.tmp) if ".bak-tune-up-" in f)

    def test_merge_keeps_every_other_key(self):
        orig = {"model": "opus", "permissions": {"allow": ["Read"]}, "env": {"OTHER": "x"}, "hooks": {}}
        self.write(json.dumps(orig))
        code, so, _ = self.run_cli(FLAG, "CLAUDE_MEM_TELEMETRY=0")
        self.assertEqual(code, 0)
        res = json.loads(so)
        self.assertTrue(res["written"])
        got = json.loads(self.read())
        want = dict(orig, env={"OTHER": "x", "CLAUDE_CODE_ENABLE_FUNCTION_HOOKS": "1", "CLAUDE_MEM_TELEMETRY": "0"})
        self.assertEqual(got, want)
        self.assertEqual(res["changed"]["CLAUDE_MEM_TELEMETRY"], {"before": None, "after": "0"})

    def test_invalid_json_writes_nothing(self):
        self.write('{"env": {,}')
        code, _, se = self.run_cli(FLAG)
        self.assertEqual(code, 1)
        self.assertIn("not valid JSON", se)
        self.assertEqual(self.read(), '{"env": {,}')
        self.assertEqual(os.listdir(self.tmp), ["settings.json"])

    def test_non_object_env_writes_nothing(self):
        self.write('{"env": []}')
        self.assertEqual(self.run_cli(FLAG)[0], 1)
        self.assertEqual(self.read(), '{"env": []}')

    def test_dated_backup_never_replaced(self):
        self.write('{"a": 1}')
        self.run_cli(FLAG)
        self.run_cli("CLAUDE_MEM_TELEMETRY=0")
        baks = self.backups()
        self.assertEqual(len(baks), 2)
        for b in baks:
            self.assertRegex(b, r"^settings\.json\.bak-tune-up-\d{8}-\d{6}(-\d+)?$")
        with open(os.path.join(self.tmp, baks[0]), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), '{"a": 1}')

    def test_refuses_secret_like_keys(self):
        self.write('{"a": 1}')
        for key in ("TYPESAFE_API_KEY", "GH_TOKEN", "client_secret", "DB_PASSWORD"):
            code, _, se = self.run_cli(FLAG, key + "=abc")
            self.assertEqual(code, 1, key)
            self.assertIn("secret", se)
        self.assertEqual(self.read(), '{"a": 1}')
        self.assertEqual(self.backups(), [])

    def test_bad_pair_rejected(self):
        self.write('{"a": 1}')
        self.assertEqual(self.run_cli("NOEQUALS")[0], 1)
        self.assertEqual(self.run_cli("BAD-NAME=1")[0], 1)
        self.assertEqual(self.read(), '{"a": 1}')

    def test_no_change_no_write_no_backup(self):
        self.write('{"env": {"CLAUDE_CODE_ENABLE_FUNCTION_HOOKS": "1"}}')
        res = json.loads(self.run_cli(FLAG)[1])
        self.assertFalse(res["written"])
        self.assertEqual(self.backups(), [])

    def test_missing_file_created(self):
        res = json.loads(self.run_cli(FLAG)[1])
        self.assertTrue(res["written"])
        self.assertNotIn("backup", res)
        self.assertEqual(json.loads(self.read()), {"env": {"CLAUDE_CODE_ENABLE_FUNCTION_HOOKS": "1"}})

    def test_atomic_failure_leaves_original(self):
        self.write('{"keep": true}')
        with mock.patch.object(settings_merge.os, "replace", side_effect=OSError("disk full")):
            code, _, se = self.run_cli(FLAG)
        self.assertEqual(code, 1)
        self.assertEqual(self.read(), '{"keep": true}')
        self.assertFalse([f for f in os.listdir(self.tmp) if f.endswith(".tmp")])

    def test_uses_temp_file_in_same_folder(self):
        self.write('{"keep": true}')
        seen = []
        real = os.replace

        def spy(src, dst):
            seen.append((os.path.dirname(src), dst))
            return real(src, dst)

        with mock.patch.object(settings_merge.os, "replace", side_effect=spy):
            self.assertEqual(self.run_cli(FLAG)[0], 0)
        self.assertEqual(seen, [(self.tmp, self.path)])

    def test_concurrent_change_aborts(self):
        self.write('{"keep": true}')
        real = settings_merge.write_atomic

        def racing(path, data, st):
            with open(path, "w", encoding="utf-8") as fh:
                fh.write('{"other": "writer"}')
            return real(path, data, st)

        with mock.patch.object(settings_merge, "write_atomic", side_effect=racing):
            code, _, se = self.run_cli(FLAG)
        self.assertEqual(code, 1)
        self.assertIn("changed on disk", se)
        self.assertEqual(self.read(), '{"other": "writer"}')

    def test_drop_plugin_takes_only_that_id(self):
        orig = {"enabledPlugins": {"a@a": True, "b@b": True, "c@c": False}, "env": {"X": "1"}, "hooks": {}}
        self.write(json.dumps(orig))
        self.assertTrue(settings_merge.drop_plugin(self.path, "b@b"))
        self.assertEqual(json.loads(self.read()), dict(orig, enabledPlugins={"a@a": True, "c@c": False}))
        with open(os.path.join(self.tmp, self.backups()[0]), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), orig)
        self.assertFalse(settings_merge.drop_plugin(self.path, "b@b"))  # not there: no write, no backup
        self.assertEqual(len(self.backups()), 1)
        self.write("{broken")
        with self.assertRaises(settings_merge.MergeError):
            settings_merge.drop_plugin(self.path, "a@a")
        self.assertEqual(self.read(), "{broken")
        self.assertFalse(settings_merge.drop_plugin(os.path.join(self.tmp, "none.json"), "a@a"))

    def test_output_is_valid_indented_json(self):
        self.write('{"a": 1}')
        self.run_cli(FLAG)
        text = self.read()
        self.assertTrue(re.search(r'^  "env": \{', text, re.M))
        json.loads(text)

    def cli(self, *argv):
        so, se = io.StringIO(), io.StringIO()
        with redirect_stdout(so), redirect_stderr(se):
            try:
                code = settings_merge.main(list(argv) + ["--path", self.path])
            except SystemExit as e:
                code = e.code
        return code, so.getvalue(), se.getvalue()

    def test_writes_opus_keeps_other_keys(self):
        orig = {"model": "sonnet", "env": {"A": "1"}, "hooks": {}}
        self.write(json.dumps(orig))
        code, so, _ = self.cli("--set-model", "opus")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(self.read()), dict(orig, model="opus"))
        self.assertEqual(len(self.backups()), 1)
        res = json.loads(so)
        self.assertEqual(res["model"], {"before": "sonnet", "after": "opus", "changed": True})
        self.assertEqual(res["changed"], {})

    def test_already_opus_no_write(self):
        self.write('{"model": "opus"}')
        code, so, _ = self.cli("--set-model", "opus")
        self.assertEqual(code, 0)
        self.assertFalse(json.loads(so)["written"])
        self.assertEqual(self.backups(), [])

    def test_missing_file_only_model(self):
        code, _, _ = self.cli("--set-model", "opus")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(self.read()), {"model": "opus"})

    def test_null_model_env_only_ok(self):
        self.write('{"model": null}')
        code, _, _ = self.cli("--set-env", FLAG)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(self.read()), {"model": None, "env": {"CLAUDE_CODE_ENABLE_FUNCTION_HOOKS": "1"}})
        self.write('{"model": null}')
        code, _, se = self.cli("--set-model", "opus")
        self.assertEqual(code, 1)
        self.assertEqual(self.read(), '{"model": null}')

    def test_non_string_model_error(self):
        self.write('{"model": 5}')
        code, _, se = self.cli("--set-model", "opus")
        self.assertEqual(code, 1)
        self.assertIn("error:", se)
        self.assertEqual(self.read(), '{"model": 5}')
        self.assertEqual(self.backups(), [])

    def test_both_flags_one_backup(self):
        self.write('{"model": "sonnet"}')
        code, _, _ = self.cli("--set-model", "opus", "--set-env", FLAG)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(self.read()), {"model": "opus", "env": {"CLAUDE_CODE_ENABLE_FUNCTION_HOOKS": "1"}})
        self.assertEqual(len(self.backups()), 1)

    def test_env_named_model_not_confused(self):
        self.write('{"model": "sonnet"}')
        _, so, _ = self.cli("--set-env", "model=x")
        res = json.loads(so)
        self.assertEqual(res["changed"], {"model": {"before": None, "after": "x"}})
        self.assertNotIn("model", res)
        self.assertEqual(json.loads(self.read()), {"model": "sonnet", "env": {"model": "x"}})

    def test_refuses_other_models(self):
        self.write('{"model": "sonnet"}')
        for m in ("fable", "sonnet", "opus[1m]"):
            code, _, _ = self.cli("--set-model", m)
            self.assertNotEqual(code, 0)
        self.assertEqual(self.read(), '{"model": "sonnet"}')
        self.assertEqual(self.backups(), [])

    def test_neither_flag_error(self):
        self.write('{"a": 1}')
        code, _, _ = self.cli()
        self.assertNotEqual(code, 0)
        self.assertEqual(self.read(), '{"a": 1}')
        self.assertEqual(self.backups(), [])

    def test_skill_keep_runs_nothing_and_only_opus(self):
        text = open(os.path.join(HERE, "..", "SKILL.md"), encoding="utf-8").read()
        self.assertIn("Keep runs nothing", text)
        self.assertEqual(set(re.findall(r"--set-model\s+(\w+)", text)), {"opus"})

    # --permissions (B2)
    def perm(self, *extra):
        return self.cli("--permissions", *extra)

    def test_permissions_new_project_file(self):
        self.path = os.path.join(self.tmp, "repo", ".claude", "settings.json")
        code, so, _ = self.perm()
        self.assertEqual(code, 0)
        got = json.loads(self.read())
        self.assertEqual(got, {"permissions": {"deny": list(settings_merge.PERM_DENY),
                                               "ask": list(settings_merge.PERM_ASK)}})
        res = json.loads(so)
        self.assertTrue(res["written"])
        self.assertNotIn("backup", res)
        self.assertNotIn("defaultMode", res["permissions"])
        self.assertNotIn("Bash(rm -rf *)", self.read())
        self.assertNotIn("push", self.read())

    def test_permissions_keeps_rules_no_duplicates_other_keys(self):
        orig = {"model": "opus", "env": {"A": "1"}, "hooks": {"x": 1},
                "permissions": {"allow": ["Read", "Bash(git clean *)"], "deny": ["Bash(curl *)", "Read(.env*)"],
                                "ask": ["Bash(npm *)"], "additionalDirectories": ["/x"], "defaultMode": "default"}}
        self.write(json.dumps(orig))
        code, so, _ = self.perm()
        self.assertEqual(code, 0)
        got = json.loads(self.read())
        p = got["permissions"]
        self.assertEqual(p["allow"], ["Read", "Bash(git clean *)"])
        self.assertEqual(p["deny"], ["Bash(curl *)", "Read(.env*)", "Bash(gh pr merge *)", "Bash(supabase db reset *)"])
        self.assertNotIn("Bash(git clean *)", p["ask"])
        self.assertEqual(p["ask"][0], "Bash(npm *)")
        self.assertEqual(p["defaultMode"], "default")
        self.assertEqual(p["additionalDirectories"], ["/x"])
        self.assertEqual({k: v for k, v in got.items() if k != "permissions"},
                         {k: v for k, v in orig.items() if k != "permissions"})
        res = json.loads(so)["permissions"]
        self.assertIn({"rule": "Bash(git clean *)", "found_in": ["project:allow"]}, res["skipped"])
        self.assertIn({"rule": "Read(.env*)", "found_in": ["project:deny"]}, res["skipped"])
        self.assertNotIn("defaultMode", res)
        self.assertEqual(len(self.backups()), 1)
        with open(os.path.join(self.tmp, self.backups()[0]), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), orig)

    def test_permissions_second_run_writes_nothing(self):
        self.write("{}")
        self.assertEqual(self.perm()[0], 0)
        before, baks = self.read(), self.backups()
        code, so, _ = self.perm()
        self.assertEqual(code, 0)
        self.assertFalse(json.loads(so)["written"])
        self.assertEqual(self.read(), before)
        self.assertEqual(self.backups(), baks)

    def test_permissions_bypass_kept_never_written(self):
        self.path = os.path.join(self.cfg, "settings.json")
        os.makedirs(self.cfg)
        self.write(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
        code, so, _ = self.perm("--default-mode-auto")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(self.read())["permissions"]["defaultMode"], "bypassPermissions")
        self.assertEqual(json.loads(so)["permissions"]["defaultMode"]["note"], "kept")
        os.remove(self.path)
        self.perm("--no-merge-deny", "--default-mode-auto")
        self.assertEqual(json.loads(self.read())["permissions"]["defaultMode"], "auto")
        consts = (settings_merge.PERM_MODE,) + settings_merge.PERM_DENY + settings_merge.PERM_ASK
        self.assertFalse(any("bypass" in c for c in consts))

    def test_permissions_no_merge_deny(self):
        code, so, _ = self.perm("--no-merge-deny")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(self.read())["permissions"]["deny"], ["Read(.env*)", "Bash(supabase db reset *)"])
        self.assertNotEqual(self.cli("--no-merge-deny")[0], 0)

    def test_permissions_bad_shapes_write_nothing(self):
        for bad in ('{"permissions": []}', '{"permissions": {"deny": "Read"}}',
                    '{"permissions": {"ask": {}}}', '{"permissions": {"allow": "x"}}'):
            self.write(bad)
            code, so, se = self.perm()
            self.assertEqual(code, 1, bad)
            self.assertIn("nothing written", se)
            self.assertEqual(self.read(), bad)
            self.assertEqual(self.backups(), [])

    def test_permissions_with_env_in_one_call(self):
        self.write('{"env": {"X": "1"}}')
        code, so, _ = self.cli("--permissions", "--set-env", FLAG)
        self.assertEqual(code, 0)
        got = json.loads(self.read())
        self.assertEqual(got["env"], {"X": "1", "CLAUDE_CODE_ENABLE_FUNCTION_HOOKS": "1"})
        self.assertNotIn("defaultMode", got["permissions"])
        self.assertEqual(len(self.backups()), 1)

    # --default-mode-auto only from user settings (Claude Code ignores auto in project files)
    def test_mode_auto_refused_outside_user_settings(self):
        for path in (os.path.join(self.tmp, "repo", ".claude", "settings.json"), self.path):
            self.path = path
            code, so, se = self.cli("--default-mode-auto", "--permissions")
            self.assertEqual(code, 1)
            self.assertIn("auto only takes effect from user settings", se)
            self.assertFalse(os.path.exists(path))

    def test_mode_auto_user_file_both_dirs_and_kept(self):
        for d in (self.cfg, os.path.join(self.home, ".claude")):
            self.path = os.path.join(d, "settings.json")
            code, so, _ = self.cli("--default-mode-auto")
            self.assertEqual(code, 0, so)
            self.assertEqual(json.loads(self.read()), {"permissions": {"defaultMode": "auto"}})
        self.write(json.dumps({"permissions": {"defaultMode": "plan", "allow": ["Read"]}}))
        code, so, _ = self.cli("--default-mode-auto", "--permissions")
        got = json.loads(self.read())["permissions"]
        self.assertEqual((got["defaultMode"], got["allow"]), ("plan", ["Read"]))
        self.assertEqual(json.loads(so)["permissions"]["defaultMode"],
                         {"before": "plan", "after": "plan", "changed": False, "note": "kept"})
        self.assertEqual(got["deny"], list(settings_merge.PERM_DENY))

    # skip checks every scope of a project file
    def put(self, path, obj):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(obj if isinstance(obj, str) else json.dumps(obj))

    def slurp(self, path):
        with open(path, encoding="utf-8") as fh:
            return fh.read()

    def test_project_skips_rules_from_local_and_user(self):
        self.path = os.path.join(self.tmp, "repo", ".claude", "settings.json")
        local = os.path.join(self.tmp, "repo", ".claude", "settings.local.json")
        user = os.path.join(self.cfg, "settings.json")
        self.put(local, {"permissions": {"allow": ["Bash(git clean *)"]}})
        self.put(user, {"permissions": {"ask": ["Read(.env*)"], "allow": ["Bash(gh pr merge:*)"]}})
        before = [self.slurp(f) for f in (local, user)]
        code, so, _ = self.perm()
        self.assertEqual(code, 0)
        res = json.loads(so)["permissions"]
        self.assertIn({"rule": "Bash(git clean *)", "found_in": ["local:allow"]}, res["skipped"])
        self.assertIn({"rule": "Read(.env*)", "found_in": ["user:ask"]}, res["skipped"])
        self.assertIn({"rule": "Bash(gh pr merge *)", "found_in": ["user:allow"]}, res["skipped"])
        self.assertEqual(json.loads(self.read())["permissions"]["deny"], ["Bash(supabase db reset *)"])
        self.assertEqual([self.slurp(f) for f in (local, user)], before)

    def test_project_bad_readonly_scope_writes_nothing(self):
        self.path = os.path.join(self.tmp, "repo", ".claude", "settings.json")
        for other, bad in ((os.path.join(self.tmp, "repo", ".claude", "settings.local.json"), "{bad"),
                           (os.path.join(self.cfg, "settings.json"), '{"permissions": {"allow": "x"}}')):
            self.put(other, bad)
            code, so, se = self.perm()
            self.assertEqual(code, 1, other)
            self.assertIn("nothing written", se)
            self.assertFalse(os.path.exists(self.path))
            os.remove(other)

    def test_user_target_reads_only_itself(self):
        self.path = os.path.join(self.cfg, "settings.json")
        self.put(os.path.join(self.home, ".claude", "settings.json"), "{bad")
        self.put(os.path.join(self.cfg, "settings.local.json"), "{bad")
        code, so, se = self.perm()
        self.assertEqual(code, 0, se)
        self.assertEqual(json.loads(so)["permissions"]["skipped"], [])

    def test_legacy_colon_form_counts_as_same(self):
        self.write(json.dumps({"permissions": {"allow": ["Bash(gh pr merge:*)"]}}))
        code, so, _ = self.perm()
        self.assertNotIn("Bash(gh pr merge *)", json.loads(self.read())["permissions"]["deny"])
        self.assertIn({"rule": "Bash(gh pr merge *)", "found_in": ["project:allow"]},
                      json.loads(so)["permissions"]["skipped"])


if __name__ == "__main__":
    unittest.main()
