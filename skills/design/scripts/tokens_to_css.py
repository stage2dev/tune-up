#!/usr/bin/env python3
"""Turn the design tokens of a DESIGN.md into CSS variables (stdlib only).

Accepted format (a tiny YAML subset, the one tune-up's design template uses):
  * the tokens live in a frontmatter block between two lines that are `---`
    (a file with no `---` is read whole);
  * 2-space indentation; `key: value` or `key:` followed by indented children;
  * values: plain, "double-quoted" or 'single-quoted' scalars; `#` starts a
    comment at line start or after a space outside quotes, so QUOTE hex colors;
  * no lists, no anchors, no multi-line scalars, no tabs;
  * references like "{colors.primary}" are allowed anywhere in a value.

Variable names:
  colors.X                  -> --color-X
  typography.X.fontFamily   -> --type-X-font-family  (camelCase -> kebab-case)
  rounded.X                 -> --rounded-X
  spacing.X                 -> --space-X
  components.X.backgroundColor -> --comp-X-background-color
  any other top-level group -> --<group>-<path>
  colors_dark.X (optional)  -> --color-X inside the dark theme blocks; must
                               have primary, secondary, surface, text, error;
                               a {reference} there means the light value
Contrast (WCAG) of text/surface and surface/primary below 4.5 is a warning.
References resolve to var(--name) of the referenced token.

Usage:
  tokens_to_css.py DESIGN.md                       print the :root block
  tokens_to_css.py DESIGN.md --prototype TEMPLATE.html --out index.html
      replaces /*TOKENS*/ with the :root block and {{name}} / {{description}}
      with the tokens' name / description; fails if a token the template
      needs is missing.
"""
import argparse
import re
import sys

GROUPS = {"colors": "color", "rounded": "rounded", "spacing": "space",
          "typography": "type", "components": "comp"}
REF = re.compile(r"\{([A-Za-z0-9_.-]+)\}")
VAR_USE = re.compile(r"var\((--[A-Za-z0-9-]+)\)")
HEX = re.compile(r"#([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})")
REQUIRED_COLORS = ("primary", "secondary", "surface", "text", "error")
# the template has a fallback for these, so dark can reset them to `initial`
OPTIONAL_COLORS = ("muted", "border", "success", "warning")


class TokenError(ValueError):
    pass


def _strip_comment(text):
    """Drop a trailing ` # comment` that is outside quotes."""
    quote = None
    for i, ch in enumerate(text):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (i == 0 or text[i - 1] in " \t"):
            return text[:i]
    return text


def _scalar(raw):
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw


def frontmatter(text):
    """Return the lines of the frontmatter block (or all lines if none)."""
    lines = text.splitlines()
    marks = [i for i, ln in enumerate(lines) if ln.strip() == "---"]
    if len(marks) >= 2 and marks[0] == 0:
        return lines[1:marks[1]]
    return lines


def parse(lines):
    """Parse the YAML subset into nested dicts of strings."""
    root = {}
    stack = [(-1, root)]
    for no, line in enumerate(lines, 1):
        if "\t" in line[: len(line) - len(line.lstrip())]:
            raise TokenError("line %d: tab indentation not supported" % no)
        body = _strip_comment(line).rstrip()
        if not body.strip():
            continue
        indent = len(body) - len(body.lstrip(" "))
        if indent % 2:
            raise TokenError("line %d: indent must be a multiple of 2" % no)
        key, sep, value = body.strip().partition(":")
        if not sep or not key or " " in key:
            raise TokenError("line %d: expected `key: value`" % no)
        while stack and stack[-1][0] >= indent:
            stack.pop()
        if not stack:
            raise TokenError("line %d: bad indentation" % no)
        parent = stack[-1][1]
        if value.strip() == "":
            child = {}
            parent[key] = child
            stack.append((indent, child))
        else:
            parent[key] = _scalar(value)
    return root


def kebab(name):
    return re.sub(r"(?<=[a-z0-9])([A-Z])", r"-\1", name).lower()


def flatten(tree):
    """Return {token path: value} with dotted paths, leaves only."""
    out = {}

    def walk(node, path):
        for k, v in node.items():
            p = path + [k]
            if isinstance(v, dict):
                walk(v, p)
            else:
                out[".".join(p)] = v
    walk(tree, [])
    return out


def var_name(path):
    parts = path.split(".")
    group = GROUPS.get(parts[0], kebab(parts[0]))
    return "--" + "-".join([group] + [kebab(p) for p in parts[1:]])


def resolve(value, flat):
    def sub(m):
        if m.group(1) not in flat:
            raise TokenError("broken reference {%s}" % m.group(1))
        return "var(%s)" % var_name(m.group(1))
    return REF.sub(sub, value)


def literal(value, flat, seen=()):
    """Replace references by the values they point at (cycles stay as is)."""
    def sub(m):
        path = m.group(1)
        if path not in flat or path in seen:
            return m.group(0)  # resolve() reports broken ones
        return literal(flat[path], flat, seen + (path,))
    return REF.sub(sub, value)


def to_variables(tree):
    """Return ordered list of (css variable, css value)."""
    flat = flatten({k: v for k, v in tree.items() if k != "colors_dark"})
    meta = ("name", "description")
    return [(var_name(p), resolve(v, flat)) for p, v in flat.items()
            if p not in meta]


def root_block(pairs):
    body = "\n".join("  %s: %s;" % (n, v) for n, v in pairs)
    return ":root {\n%s\n}" % body


def _luminance(value):
    m = HEX.fullmatch(value.strip())
    if not m:
        return None
    h = m.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
               for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(one, two):
    """WCAG ratio of two hex colors; None if either is not a hex color."""
    a, b = _luminance(one), _luminance(two)
    if a is None or b is None:
        return None
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def contrast_warnings(colors, theme):
    """Warnings for the two text pairs; `colors` is {name: raw value}."""
    def hex_of(name):
        value = colors.get(name, "")
        for _ in range(len(colors)):  # follow "{colors.x}" chains, never loop
            m = REF.fullmatch(value)
            if not m or not m.group(1).startswith("colors."):
                break
            value = colors.get(m.group(1)[len("colors."):], "")
        return value

    out = []
    for fg, bg in (("text", "surface"), ("surface", "primary")):
        a, b = hex_of(fg), hex_of(bg)
        ratio = contrast_ratio(a, b)
        if ratio is None:
            out += ["contrast not checked: %s.%s" % (theme, n)
                    for n, v in ((fg, a), (bg, b)) if _luminance(v) is None]
            continue
        if ratio < 4.5:
            out.append("%s: contrast of %s on %s is %.2f:1, below 4.5:1"
                       % (theme, fg, bg, ratio))
    return out


def theme_css(tree):
    """Return (css for both themes, list of warnings)."""
    pairs = to_variables(tree)
    colors = tree.get("colors")
    light = flatten(colors) if isinstance(colors, dict) else {}
    warnings = contrast_warnings(light, "colors")
    head = [("color-scheme", "light")]
    if "colors_dark" not in tree:
        return root_block(head + pairs), warnings

    group = tree["colors_dark"]
    dark = flatten(group) if isinstance(group, dict) else {}
    missing = [n for n in REQUIRED_COLORS if n not in dark]
    if missing:
        raise TokenError("colors_dark is missing: " + ", ".join(missing))
    flat = flatten({k: v for k, v in tree.items() if k != "colors_dark"})
    # a var() would read the dark value on the same element and can form a cycle
    dark = {n: literal(v, flat) for n, v in dark.items()}
    over = [("color-scheme", "dark")]
    over += [(var_name("colors." + n), resolve(v, flat)) for n, v in dark.items()]
    for n in light:
        if n in dark:
            continue
        if n in OPTIONAL_COLORS:
            over.append((var_name("colors." + n), "initial"))
        else:
            warnings.append("colors.%s is not in colors_dark: dark keeps the light value" % n)
    warnings += ["colors_dark.%s is not in colors" % n for n in dark if n not in light]
    warnings += contrast_warnings(dict(light, **dark), "colors_dark")

    block = root_block(over)
    # --theme-toggle shows the template's light/dark button
    css = "\n".join([
        root_block(head + pairs + [("--theme-toggle", "inline-block")]),
        "@media (prefers-color-scheme: dark) {\n%s\n}"
        % block.replace(":root", ':root:not([data-theme="light"])', 1),
        block.replace(":root", ':root[data-theme="dark"]', 1),
    ])
    return css, warnings


def build_prototype(template, tree, css):
    """Fill the template; every var(--x) it uses must be defined."""
    defined = {n for n, _ in to_variables(tree)}
    missing = sorted(set(VAR_USE.findall(template)) - defined)
    if missing:
        raise TokenError("tokens missing for the template: " + ", ".join(missing))
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    out = template.replace("/*TOKENS*/", css)
    out = out.replace("{{name}}", esc(tree.get("name", "App")))
    return out.replace("{{description}}", esc(tree.get("description", "")))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("design")
    ap.add_argument("--prototype", help="HTML template with /*TOKENS*/")
    ap.add_argument("--out", help="output file for --prototype")
    args = ap.parse_args(argv)
    try:
        with open(args.design, encoding="utf-8") as f:
            tree = parse(frontmatter(f.read()))
        css, warnings = theme_css(tree)
        for w in warnings:
            print("warning: " + w, file=sys.stderr)
        if not args.prototype:
            print(css)
            return 0
        if not args.out:
            raise TokenError("--prototype needs --out")
        with open(args.prototype, encoding="utf-8") as f:
            html = build_prototype(f.read(), tree, css)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(html)
        print("wrote " + args.out)
        return 0
    except (TokenError, OSError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
