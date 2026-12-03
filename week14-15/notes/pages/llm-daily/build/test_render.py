"""Regression checks for Logseq inline rendering."""

import unittest

from render import inline


class UnderlineTests(unittest.TestCase):
    def test_logseq_underline_keeps_inline_code(self):
        self.assertEqual(
            inline("<ins>`keys.transpose(-2, -1)`</ins>"),
            "<ins><code>keys.transpose(-2, -1)</code></ins>",
        )

    def test_code_and_other_tags_remain_literal(self):
        self.assertEqual(
            inline("`<ins>x</ins>` <ins class='custom'>y</ins> <em>z</em>"),
            "<code>&lt;ins&gt;x&lt;/ins&gt;</code> &lt;ins class=&#x27;custom&#x27;&gt;"
            "y&lt;/ins&gt; &lt;em&gt;z&lt;/em&gt;",
        )

    def test_underline_in_link_label_does_not_change_destination(self):
        self.assertEqual(
            inline("[<ins>Evidence</ins>](https://example.com/?a=1&b=2)"),
            '<a href="https://example.com/?a=1&amp;b=2"><ins>Evidence</ins></a>',
        )


if __name__ == "__main__":
    unittest.main()
