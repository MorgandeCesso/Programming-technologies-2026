import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app.documents import Chunk, read_chunks, windows
from app.database import Index, IndexUnavailable

ROOT = Path(__file__).resolve().parents[1]


class DocumentsTest(unittest.TestCase):
    def test_long_section_preserves_overlap_and_tail(self):
        chunks = list(windows("один два три четыре пять шесть семь", 4, 1))
        self.assertEqual(chunks, ["один два три четыре", "четыре пять шесть семь"])

    def test_corpus(self):
        chunks = read_chunks(ROOT / "knowledge")
        self.assertEqual(len(chunks), 11)
        self.assertEqual(len({(c.source, c.number) for c in chunks}), 11)
        self.assertTrue(any("шкаф Б-3" in c.text and "RM-203" in c.text for c in chunks))


class IndexTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.index = Index(Path(folder.name) / "index.db")
        self.chunks = [Chunk("rules.md", 1, "alpha"), Chunk("rules.md", 2, "beta")]

    def test_empty_index(self):
        with self.assertRaises(IndexUnavailable):
            self.index.require_model("demo")

    def test_search_reopen_and_rebuild(self):
        self.index.replace(self.chunks, [[1, 0], [0, 1]], "demo")
        reopened = Index(self.index.path)
        hit, = reopened.search([0, 1], 1, "demo")
        self.assertEqual((hit["text"], hit["number"]), ("beta", 2))
        self.assertAlmostEqual(hit["distance"], 0)
        self.index.replace(self.chunks[:1], [[1, 0]], "demo")
        self.assertEqual(len(reopened.search([1, 0], 5, "demo")), 1)
        with self.assertRaises(IndexUnavailable):
            reopened.search([1, 0], 1, "different")

    def test_failed_replace_preserves_previous_data(self):
        self.index.replace(self.chunks[:1], [[1, 0]], "demo")
        with self.assertRaises(ValueError):
            self.index.replace(self.chunks, [[0, 1], [1]], "demo")
        self.assertEqual(self.index.search([1, 0], 5, "demo")[0]["text"], "alpha")

    def test_same_model_new_dimension_requires_rebuild(self):
        self.index.replace(self.chunks[:1], [[1, 0]], "demo")
        with self.assertRaises(IndexUnavailable):
            self.index.search([0, 0, 1], 1, "demo")
