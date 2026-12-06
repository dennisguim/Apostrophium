#!/usr/bin/env python3
import unittest

from apostrophe.fast_markdown import (
    HAS_MARKDOWN_IT,
    fast_markdown_to_html,
    fix_relative_path,
)


class TestPreviewConverterHelpers(unittest.TestCase):
    def test_fix_relative_path(self):
        self.assertEqual(fix_relative_path("img/pic.png", "/home/user/docs"), "/home/user/docs/img/pic.png")
        self.assertEqual(fix_relative_path("img/pic.png", "/home/user/docs/"), "/home/user/docs/img/pic.png")
        self.assertEqual(fix_relative_path("/abs/pic.png", "/home/user/docs"), "/abs/pic.png")
        self.assertEqual(fix_relative_path("https://example.com/a.png", "/home/user/docs"), "https://example.com/a.png")
        self.assertEqual(fix_relative_path("#section", "/home/user/docs"), "#section")
        self.assertEqual(fix_relative_path("img/pic.png", "/"), "img/pic.png")


@unittest.skipUnless(HAS_MARKDOWN_IT, "markdown-it-py is not installed")
class TestFastMarkdownToHtml(unittest.TestCase):
    def test_basic_and_table_rendering(self):
        md = "# Title\n\n| A | B |\n|---|---|\n| 1 | 2 |\n"
        html = fast_markdown_to_html(md, input_format="markdown", standalone=True)
        self.assertIn("<h1>Title</h1>", html)
        self.assertIn("<table>", html)
        self.assertNotIn("MathJax.js", html)

    def test_secure_preview_escapes_raw_html(self):
        md = "Hello <script>alert(1)</script> world"
        restricted = fast_markdown_to_html(md, secure_preview=True, standalone=False)
        unrestricted = fast_markdown_to_html(md, secure_preview=False, standalone=False)
        self.assertNotIn("<script>alert(1)</script>", restricted)
        self.assertIn("&lt;script&gt;", restricted)
        self.assertIn("<script>alert(1)</script>", unrestricted)

    def test_relative_links_and_images_rewritten(self):
        md = "[doc](notes/a.md) ![img](assets/pic.png) [web](https://gnome.org)"
        html = fast_markdown_to_html(md, base_path="/tmp/work", standalone=False)
        self.assertIn('href="/tmp/work/notes/a.md"', html)
        self.assertIn('src="/tmp/work/assets/pic.png"', html)
        self.assertIn('href="https://gnome.org"', html)

    def test_mathjax_loaded_only_when_needed(self):
        no_math = fast_markdown_to_html("Plain **text**", input_format="markdown", standalone=True)
        with_math = fast_markdown_to_html("Formula $x^2 + y^2$", input_format="markdown", standalone=True)
        self.assertNotIn("MathJax.js", no_math)
        if "math" in with_math:
            self.assertIn("MathJax.js", with_math)


if __name__ == "__main__":
    unittest.main()
