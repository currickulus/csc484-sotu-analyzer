#!/usr/bin/env python3
"""Unit tests for sotu_analyzer.py (Python standard library unittest).

Run from the project folder:
    python3 -m unittest -v
"""

import os
import subprocess
import sys
import unittest
from collections import Counter

import sotu_analyzer as sa

HERE = os.path.dirname(os.path.abspath(__file__))
SPEECH = os.path.join(HERE, "sotu_speech.txt")


class WordTests(unittest.TestCase):
    def test_punctuation_is_removed_and_case_is_ignored(self):
        self.assertEqual(sa.extract_words('The Union, "today": freedom!'),
                         ["the", "union", "today", "freedom"])

    def test_apostrophes_and_hyphens_stay_inside_words(self):
        self.assertEqual(sa.extract_words("the nation's old-age plan"),
                         ["the", "nation's", "old-age", "plan"])

    def test_em_dash_separates_words(self):
        self.assertEqual(sa.extract_words("1914\u201499 years"),
                         ["1914", "99", "years"])

    def test_word_length_ignores_inner_punctuation(self):
        self.assertEqual(sa.word_length("ever-increasing"), 14)
        self.assertEqual(sa.word_length("nation's"), 7)


class SentenceTests(unittest.TestCase):
    def test_plain_sentences(self):
        self.assertEqual(sa.count_sentences("One. Two! Three?"), 3)

    def test_abbreviations_do_not_end_sentences(self):
        text = "Mr. President, Dr. Smith visited the U.S. today. He left."
        self.assertEqual(sa.count_sentences(text), 2)

    def test_sentence_ending_with_a_closing_quote(self):
        self.assertEqual(sa.count_sentences('He said "Go home." Then he left.'), 2)

    def test_last_sentence_without_period_counts(self):
        self.assertEqual(sa.count_sentences("First one. Second one"), 2)

    def test_decimal_point_does_not_end_a_sentence(self):
        self.assertEqual(sa.count_sentences("It grew 3.5 percent. Done."), 2)


class StatisticsTests(unittest.TestCase):
    def test_small_text(self):
        text = "Cats run. Dogs run fast."
        stats = sa.summary_statistics(text)
        self.assertEqual(stats["word_count"], 5)
        self.assertEqual(stats["unique_words"], 4)
        self.assertEqual(stats["characters_total"], len(text))
        self.assertEqual(stats["characters_no_whitespace"], 20)
        self.assertEqual(stats["sentence_count"], 2)
        self.assertAlmostEqual(stats["average_word_length"], 18 / 5)
        self.assertAlmostEqual(stats["average_sentence_length"], 2.5)

    def test_frequency_buckets_cover_every_unique_word(self):
        counts = Counter({"a": 1, "b": 3, "c": 7, "d": 12, "e": 30, "f": 80})
        rows = sa.frequency_distribution(counts)
        self.assertEqual([n for _, n in rows], [1, 1, 1, 1, 1, 1])

    def test_ties_are_broken_alphabetically(self):
        counts = Counter({"beta": 2, "alpha": 2, "gamma": 5})
        self.assertEqual(sa.top_frequent_words(counts),
                         [("gamma", 5), ("alpha", 2), ("beta", 2)])


class SpeechFileTests(unittest.TestCase):
    """Checks against the real speech file used for the assignment."""

    @classmethod
    def setUpClass(cls):
        cls.text = sa.read_speech(SPEECH)
        cls.stats = sa.summary_statistics(cls.text)

    def test_summary_numbers(self):
        self.assertEqual(self.stats["word_count"], 3316)
        self.assertEqual(self.stats["unique_words"], 1027)
        self.assertEqual(self.stats["characters_total"], 19264)
        self.assertEqual(self.stats["characters_no_whitespace"], 15889)
        self.assertEqual(self.stats["sentence_count"], 148)
        self.assertAlmostEqual(self.stats["average_word_length"], 4.68, places=2)
        self.assertAlmostEqual(self.stats["average_sentence_length"], 22.41,
                               places=2)

    def test_buckets_add_up_to_unique_words(self):
        counts = Counter(sa.extract_words(self.text))
        rows = sa.frequency_distribution(counts)
        self.assertEqual(sum(n for _, n in rows), len(counts))

    def test_report_contains_every_table(self):
        report = sa.format_report("sotu_speech.txt", self.text)
        for heading in ("Summary Statistics", "Word Frequency Distribution",
                        "Top 25 Most Frequent Words", "Top 10 Longest Words"):
            self.assertIn(heading, report)


class CommandLineTests(unittest.TestCase):
    def run_program(self, *args):
        return subprocess.run(
            [sys.executable, os.path.join(HERE, "sotu_analyzer.py"), *args],
            capture_output=True, text=True, cwd=HERE)

    def test_default_file(self):
        result = self.run_program()
        self.assertEqual(result.returncode, 0)
        self.assertIn("3,316", result.stdout)

    def test_filename_argument(self):
        result = self.run_program("sotu_speech.txt")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Top 10 Longest Words", result.stdout)

    def test_missing_file_gives_an_error(self):
        result = self.run_program("no_such_speech.txt")
        self.assertEqual(result.returncode, 1)
        self.assertIn("could not find", result.stdout)


if __name__ == "__main__":
    unittest.main()
