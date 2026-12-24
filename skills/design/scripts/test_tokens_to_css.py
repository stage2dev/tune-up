import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tokens_to_css as t  # noqa: E402

TEMPLATE = os.path.join(HERE, "..", "templates", "prototype.html")
SAMPLE = '''---
name: "Sample App"
description: A sample # trailing comment
colors:
  primary: "#112233"   # brand
  secondary: '#445566'
  surface: "#ffffff"
  text: "#111111"
  error: "#cc0000"
typography:
  body:
    fontFamily: "Inter, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: "1.5"
  heading:
    fontFamily: "Inter, sans-serif"
    fontSize: "32px"
    fontWeight: 700
rounded:
  md: "8px"
spacing:
  sm: "8px"
  md: "16px"
  lg: "32px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    rounded: "{rounded.md}"
---

# Prose with: colons
'''


class ParseTests(unittest.TestCase):
    def tree(self, text=SAMPLE):
        return t.parse(t.frontmatter(text))

    def test_nested_and_quotes(self):
        tr = self.tree()
        self.assertEqual(tr["colors"]["primary"], "#112233")
        self.assertEqual(tr["colors"]["secondary"], "#445566")
        self.assertEqual(tr["typography"]["body"]["fontWeight"], "400")

    def test_comment_rules(self):
        tr = self.tree()
        self.assertEqual(tr["description"], "A sample")
        tr2 = t.parse(['a: "x # y"', 'b: #fff'])
        self.assertEqual(tr2["a"], "x # y")
        self.assertEqual(tr2["b"], {})  # unquoted `#fff` is a comment: quote hex colors

    def test_prose_ignored(self):
        self.assertNotIn("Prose with", str(self.tree()))

    def test_no_frontmatter_reads_whole(self):
        self.assertEqual(self.tree("a:\n  b: 1\n"), {"a": {"b": "1"}})

    def test_bad_indent_and_tab(self):
        with self.assertRaises(t.TokenError):
            t.parse(["a:", "   b: 1"])
        with self.assertRaises(t.TokenError):
            t.parse(["a:", "\tb: 1"])
        with self.assertRaises(t.TokenError):
            t.parse(["just text"])


class NameTests(unittest.TestCase):
    def test_names(self):
        self.assertEqual(t.var_name("colors.primary"), "--color-primary")
        self.assertEqual(t.var_name("typography.body.fontFamily"), "--type-body-font-family")
        self.assertEqual(t.var_name("spacing.lg"), "--space-lg")
        self.assertEqual(t.var_name("rounded.md"), "--rounded-md")
        self.assertEqual(t.var_name("components.button-primary.backgroundColor"),
                         "--comp-button-primary-background-color")
        self.assertEqual(t.var_name("shadows.cardSoft"), "--shadows-card-soft")


class CssTests(unittest.TestCase):
    def css(self):
        return t.root_block(t.to_variables(t.parse(t.frontmatter(SAMPLE))))

    def test_root_block(self):
        css = self.css()
        self.assertTrue(css.startswith(":root {"))
        self.assertIn("--color-primary: #112233;", css)
        self.assertIn("--type-heading-font-weight: 700;", css)
        self.assertNotIn("--name", css)

    def test_reference_resolved(self):
        self.assertIn("--comp-button-primary-background-color: var(--color-primary);", self.css())
        self.assertIn("--comp-button-primary-rounded: var(--rounded-md);", self.css())

    def test_broken_reference(self):
        with self.assertRaises(t.TokenError):
            t.to_variables({"components": {"x": {"c": "{colors.nope}"}}})


class PrototypeTests(unittest.TestCase):
    def run_cli(self, design_text, out):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "DESIGN.md")
            with open(src, "w", encoding="utf-8") as f:
                f.write(design_text)
            dst = os.path.join(d, out)
            r = subprocess.run([sys.executable, os.path.join(HERE, "tokens_to_css.py"), src,
                                "--prototype", TEMPLATE, "--out", dst],
                               capture_output=True, text=True)
            html = open(dst, encoding="utf-8").read() if os.path.exists(dst) else None
            return r, html

    def test_prototype_offline_and_filled(self):
        r, html = self.run_cli(SAMPLE, "index.html")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("--color-primary: #112233;", html)
        self.assertIn("Sample App", html)
        self.assertNotIn("/*TOKENS*/", html)
        self.assertNotIn("{{", html)
        self.assertNotIn("http", html)
        self.assertNotIn("<link", html)
        self.assertNotIn("<script src", html)

    def test_missing_token_fails(self):
        r, html = self.run_cli(SAMPLE.replace('  error: "#cc0000"\n', ""), "index.html")
        self.assertEqual(r.returncode, 1)
        self.assertIn("--color-error", r.stderr)
        self.assertIsNone(html)

    def test_name_is_escaped(self):
        tree = t.parse(t.frontmatter(SAMPLE))
        tree["name"] = "<b>&"
        with open(TEMPLATE, encoding="utf-8") as f:
            html = t.build_prototype(f.read(), tree, t.root_block(t.to_variables(tree)))
        self.assertIn("&lt;b&gt;&amp;", html)

    def test_cli_prints_root(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "D.md")
            open(src, "w", encoding="utf-8").write(SAMPLE)
            r = subprocess.run([sys.executable, os.path.join(HERE, "tokens_to_css.py"), src],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0)
            self.assertIn(":root {", r.stdout)

    def test_missing_file(self):
        r = subprocess.run([sys.executable, os.path.join(HERE, "tokens_to_css.py"), "/nonexistent/x.md"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)

DARK = '''colors_dark:
  primary: "#aabbff"
  secondary: "#99aacc"
  surface: "#101010"
  text: "#eeeeee"
  error: "#ff8888"
'''


def with_dark(dark=DARK, light_extra=""):
    text = SAMPLE.replace("typography:\n", dark + "typography:\n", 1)
    return text.replace('  error: "#cc0000"\n', '  error: "#cc0000"\n' + light_extra, 1)


class ThemeTests(unittest.TestCase):
    run_cli = PrototypeTests.run_cli

    def css(self, text):
        return t.theme_css(t.parse(t.frontmatter(text)))

    def test_light_only_has_no_dark_block(self):
        r, html = self.run_cli(SAMPLE, "index.html")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr, "")
        self.assertIn("color-scheme: light;", html)
        self.assertNotIn("color-scheme: dark;", html)
        self.assertNotIn("--theme-toggle:", html)

    def test_dark_blocks(self):
        css, warnings = self.css(with_dark())
        light, rest = css.split("@media (prefers-color-scheme: dark)")
        self.assertIn("--color-primary: #112233;", light)
        self.assertNotIn("#aabbff", light)
        self.assertNotIn("--colors-dark", css)
        self.assertIn(':root:not([data-theme="light"]) {', rest)
        self.assertIn(':root[data-theme="dark"] {', rest)
        self.assertEqual(rest.count("--color-primary: #aabbff;"), 2)
        self.assertEqual(rest.count("color-scheme: dark;"), 2)
        self.assertEqual(warnings, [])

    def test_dark_missing_required_fails(self):
        r, html = self.run_cli(with_dark(DARK.replace('  text: "#eeeeee"\n', "")), "index.html")
        self.assertEqual(r.returncode, 1)
        self.assertIn("error: colors_dark is missing: text", r.stderr)
        self.assertIsNone(html)

    def test_names_in_one_theme_only(self):
        css, warnings = self.css(with_dark(DARK + '  glow: "#123456"\n',
                                           '  muted: "#777777"\n  brand: "#000000"\n'))
        self.assertEqual(css.count("--color-muted: initial;"), 2)
        self.assertNotIn("--color-brand: initial", css)
        self.assertEqual(len(warnings), 2, warnings)
        self.assertIn("colors.brand", warnings[0])
        self.assertIn("colors_dark.glow", warnings[1])

    def test_component_follows_dark(self):
        # the component points at the variable, which dark redefines on :root
        css, _ = self.css(with_dark())
        self.assertIn("--comp-button-primary-background-color: var(--color-primary);", css)
        self.assertEqual(css.count("--comp-button-primary-background-color"), 1)

    def test_reference_in_dark_means_the_light_value(self):
        # a var() here would point at itself (or swap partners): a CSS cycle
        css, warnings = self.css(with_dark(DARK.replace('"#aabbff"', '"{colors.primary}"')
                                           .replace('"#101010"', '"{colors.text}"')
                                           .replace('"#eeeeee"', '"{colors.surface}"')))
        dark = css.split("@media (prefers-color-scheme: dark)")[1]
        self.assertIn("--color-primary: #112233;", dark)
        self.assertIn("--color-surface: #111111;", dark)
        self.assertIn("--color-text: #ffffff;", dark)
        self.assertNotIn("var(--color-", dark)
        self.assertEqual([w for w in warnings if "text on surface" in w], [])

    def test_low_contrast_warns_and_exits_zero(self):
        for text, theme in ((SAMPLE.replace('text: "#111111"', 'text: "#eeeeee"'), "colors"),
                            (with_dark(DARK.replace("#eeeeee", "#222222")), "colors_dark")):
            r, html = self.run_cli(text, "index.html")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("warning: %s: contrast of text on surface" % theme, r.stderr)
            self.assertIsNotNone(html)

    def test_non_hex_is_reported(self):
        r, _ = self.run_cli(SAMPLE.replace('"#112233"', '"rgb(1, 2, 3)"'), "index.html")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("contrast not checked: colors.primary", r.stderr)

    def test_template_is_offline_and_optional_vars_have_fallbacks(self):
        with open(TEMPLATE, encoding="utf-8") as f:
            html = f.read()
        for bad in ("http", "<link", "src=", "text-transform: uppercase"):
            self.assertNotIn(bad, html)
        required = {n for n, _ in t.to_variables(t.parse(t.frontmatter(SAMPLE)))}
        self.assertEqual(set(t.VAR_USE.findall(html)) - required, set())

    def test_project_design_template_builds(self):
        path = os.path.join(HERE, "..", "..", "..", "templates", "project", "design.md")
        with open(path, encoding="utf-8") as f:
            text = f.read().replace("{{hex}}", "#123456")
        r, html = self.run_cli(re.sub(r"\{\{[a-z_.]+\}\}", "1", text), "index.html")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('[data-theme="dark"]', html)


if __name__ == "__main__":
    unittest.main()
