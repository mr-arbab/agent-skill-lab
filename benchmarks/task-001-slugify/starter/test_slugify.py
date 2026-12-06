import unittest
from slugify import slugify


class SlugifyTests(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")

    def test_runs_collapse(self):
        self.assertEqual(slugify("a   b___c"), "a-b-c")

    def test_trim(self):
        self.assertEqual(slugify("  --Hi--  "), "hi")

    def test_digits(self):
        self.assertEqual(slugify("Route 66"), "route-66")

    def test_non_ascii_separates(self):
        self.assertEqual(slugify("café au lait"), "caf-au-lait")

    def test_empty(self):
        self.assertEqual(slugify(""), "untitled")

    def test_only_symbols(self):
        self.assertEqual(slugify("!!!"), "untitled")

    def test_max_length(self):
        self.assertEqual(slugify("hello world", 5), "hello")

    def test_max_length_trailing_hyphen(self):
        self.assertEqual(slugify("hello world", 6), "hello")

    def test_max_length_none_means_unlimited(self):
        self.assertEqual(slugify("a" * 100), "a" * 100)


if __name__ == "__main__":
    unittest.main()
