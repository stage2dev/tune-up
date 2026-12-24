import contextlib
import csv
import io
import os
import tempfile
import unittest

import direcoes
import tokens_to_css

FILES = sorted(os.listdir(direcoes.DATA))


def run(query, **kwargs):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = direcoes.main([query], **kwargs)
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class Directions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = direcoes.load(direcoes.DATA)

    def assert_three_different(self, query):
        matched, chosen = direcoes.directions(self.tables, query)
        out = direcoes.render(query, matched, chosen)
        self.assertEqual(len(chosen), 3, query)
        for axis in (lambda c: c[2]["Style Category"],
                     lambda c: c[1]["Primary"].upper(),
                     lambda c: (c[3]["Heading Font"], c[3]["Body Font"])):
            self.assertEqual(len({axis(c) for c in chosen}), 3, query)
        self.assertLessEqual(len(out), 8000, query)
        return matched

    def test_right_business(self):
        for query, business in (
                ("agenda para salão de beleza", "Beauty/Spa/Wellness Service"),
                ("sistema de clínica odontológica", "Dental Practice"),
                ("booking website for a restaurant", "Restaurant/Food Service"),
                ("loja online", "E-commerce")):
            self.assertEqual(self.assert_three_different(query)[0], business)

    def test_every_product_name(self):
        for row in self.tables["products"]:
            self.assert_three_different(row["Product Type"])

    def test_long_query_stays_small(self):
        self.assert_three_different("salon dental gym elegant dark " * 2000)

    def test_accents_and_case_do_not_matter(self):
        self.assertEqual(
            run("Salão de BELEZA")[1].split("\n", 1)[1],
            run("salao de beleza")[1].split("\n", 1)[1])

    def test_unknown_query_says_no_match(self):
        for query in ("xyzzy qwert", "elegante e moderno"):
            code, out, _ = run(query)
            self.assertEqual(code, 0)
            self.assertTrue(out.startswith('no product match for "%s"; generic'
                                           % query), out[:200])
            self.assertEqual(out.count("## Direction "), 3)

    def test_low_contrast_is_warned(self):
        out = run("sistema de clínica odontológica")[1]
        self.assertIn("surface/primary 2.60:1 WARNING below 4.5", out)

    def test_dark_request_gets_dark_surfaces(self):
        queries = ["salão de beleza escuro", "clínica sem roxo, escura"]
        queries += [r["Product Type"] + " escuro" for r in self.tables["products"]]
        for query in queries:
            for _, colors, style, _ in direcoes.directions(self.tables, query)[1]:
                self.assertTrue(direcoes.is_dark(colors), (query, style["Style Category"]))
        self.assertNotIn("no dark palette", run("salão de beleza escuro")[1])

    def test_filler_words_match_nothing(self):
        self.assertNotIn("Marketing Agency", direcoes.directions(self.tables, "clinica sem roxo")[0])

    def test_night_mode_is_dark(self):
        for query in ("painel modo noturno", "painel para a noite"):
            for _, colors, _, _ in direcoes.directions(self.tables, query)[1]:
                self.assertTrue(direcoes.is_dark(colors), query)

    def test_dark_styles_never_get_a_light_surface(self):
        dark = {"Dark Mode (OLED)", "Cyberpunk UI", "Retro-Futurism"}
        for row in self.tables["products"]:
            for _, colors, style, _ in direcoes.directions(self.tables, row["Product Type"])[1]:
                if style["Style Category"] in dark:
                    self.assertTrue(direcoes.is_dark(colors), row["Product Type"])

    def test_no_dark_palette_is_said(self):
        light = dict(self.tables, colors=[dict(r, Background="#FFFFFF") for r in self.tables["colors"]])
        matched, chosen = direcoes.directions(light, "salon dark")
        self.assertIn("no dark palette", direcoes.render("salon dark", matched, chosen))

    def test_output_pastes_into_frontmatter(self):
        block = run("salão")[1].split("## Direction 1", 1)[1]
        block = block[block.index("colors:"):block.index("## Direction 2")]
        tree = tokens_to_css.parse(block.splitlines())
        self.assertRegex(tree["colors"]["primary"], r"^#[0-9A-F]{6}$")
        self.assertEqual(tree["typography"]["heading"]["fontFamily"],
                         '"Varela Round", system-ui, sans-serif')

    def test_empty_query_is_a_usage_error(self):
        for query in ("", "  !! "):
            code, _, err = run(query)
            self.assertEqual(code, 2)
            self.assertIn("usage:", err)

    def test_missing_or_broken_data_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = run("salon", data_dir=tmp)
            self.assertEqual((code, out), (1, ""))
            self.assertIn("error: cannot read data file", err)
            for content in ("", "Product Type,Keywords\nx,y\n"):
                with open(os.path.join(tmp, "products.csv"), "w",
                          encoding="utf-8") as f:
                    f.write(content)
                code, _, err = run("salon", data_dir=tmp)
                self.assertEqual(code, 1)
                self.assertIn("broken data file", err)


class Data(unittest.TestCase):
    def test_size_and_no_links(self):
        self.assertEqual(len(FILES), 4)
        total = 0
        for name in FILES:
            with open(os.path.join(direcoes.DATA, name), "rb") as f:
                content = f.read()
            total += len(content)
            self.assertNotIn(b"http", content.lower(), name)
        self.assertLessEqual(total, 150 * 1024)

    def test_every_product_has_a_palette(self):
        def names(table):
            path = os.path.join(direcoes.DATA, table + ".csv")
            with open(path, encoding="utf-8", newline="") as f:
                return {r["Product Type"] for r in csv.DictReader(f)}
        self.assertEqual(names("products") - names("colors"), set())


if __name__ == "__main__":
    unittest.main()
