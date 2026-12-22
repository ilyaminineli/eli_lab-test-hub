#!/usr/bin/env python3
"""Regression tests for SVG import sanitization."""
import unittest

from title_render import sanitize_svg


class SvgSanitizerTests(unittest.TestCase):
    def test_removes_active_and_external_content_but_keeps_local_references(self):
        source = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" onload="alert(1)">
          <defs><linearGradient id="safe"><stop offset="0" stop-color="#fff"/></linearGradient></defs>
          <style>.shape { fill: url(#safe); }</style>
          <script>alert('not allowed')</script>
          <path class="shape" d="M0 0L100 100" onclick="alert(2)" style="filter:url(https://bad.example/filter.svg#f)"/>
          <image href="https://bad.example/remote.png" width="10" height="10"/>
        </svg>"""
        result = sanitize_svg(source, "#d6f36a")
        self.assertNotIn("<script", result.lower())
        self.assertNotIn("onload", result.lower())
        self.assertNotIn("onclick", result.lower())
        self.assertNotIn("https://bad.example", result.lower())
        self.assertIn("url(#safe)", result)
        self.assertIn('fill="#d6f36a"', result)

    def test_rejects_non_svg_documents(self):
        with self.assertRaises(ValueError):
            sanitize_svg("<html><body>not an svg</body></html>", "#d6f36a")


if __name__ == "__main__":
    unittest.main()
