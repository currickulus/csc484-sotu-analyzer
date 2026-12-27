#!/usr/bin/env python3
"""State of the Union speech analyzer.

CSC484: Advanced Topics in Software Development with Python
Critical Thinking Assignment: State of the Union Speeches
Thomas Dewing, CSU Global

Reads a speech from a text file and prints, in tables:
  * summary statistics (word count, character counts, average word
    length, average sentence length)
  * the word frequency distribution and the 25 most frequent words
  * the ten longest words

Usage:
    python3 sotu_analyzer.py                 # reads sotu_speech.txt
    python3 sotu_analyzer.py other_file.txt  # reads another speech
"""

import os
import re
import sys
from collections import Counter

DEFAULT_FILE = "sotu_speech.txt"
TOP_WORDS = 25
LONGEST_WORDS = 10

# A word is a run of letters or digits. An apostrophe or hyphen that sits
# between two letters or digits stays inside the word, so "nation's",
# "today's" and "old-age" each count as one word.
WORD_PATTERN = re.compile(r"[A-Za-z0-9]+(?:['\u2019-][A-Za-z0-9]+)*")

# Abbreviations whose periods do not end a sentence.
ABBREVIATIONS = [
    "U.S.", "U.S.A.", "Mr.", "Mrs.", "Ms.", "Dr.", "St.", "Jr.", "Sr.",
    "Gen.", "Gov.", "Sen.", "Rep.", "Prof.", "Mt.", "No.", "vs.", "etc.",
    "e.g.", "i.e.", "a.m.", "p.m.",
]

# Frequency buckets: (label, lowest count, highest count or None for no limit)
FREQUENCY_BUCKETS = [
    ("1 time", 1, 1),
    ("2-5 times", 2, 5),
    ("6-10 times", 6, 10),
    ("11-25 times", 11, 25),
    ("26-50 times", 26, 50),
    ("51+ times", 51, None),
]


def read_speech(filename):
    """Return the text of the speech file, decoded as UTF-8."""
    with open(filename, "r", encoding="utf-8-sig") as speech_file:
        return speech_file.read()


def extract_words(text):
    """Return the list of words in the text, in lower case."""
    return [match.group(0).lower().replace("\u2019", "'")
            for match in WORD_PATTERN.finditer(text)]


def count_sentences(text):
    """Count sentences, ignoring periods that belong to abbreviations."""
    protected = text
    for abbreviation in ABBREVIATIONS:
        # Hide the periods inside the abbreviation behind a placeholder.
        pattern = re.compile(r"\b" + re.escape(abbreviation), re.IGNORECASE)
        protected = pattern.sub(abbreviation.replace(".", "\x00"), protected)
    # A decimal point between two digits does not end a sentence either.
    protected = re.sub(r"(?<=\d)\.(?=\d)", "\x00", protected)
    # A sentence ends at one or more . ! or ? marks, possibly followed by
    # closing quotes, and then whitespace or the end of the text.
    endings = re.findall(r"[.!?]+[\"\u201d'\u2019)]*(?=\s|$)", protected)
    sentences = len(endings)
    # Text left after the last ending (a final sentence with no period)
    # still counts as a sentence.
    tail = re.split(r"[.!?]+[\"\u201d'\u2019)]*(?=\s|$)", protected)[-1]
    if extract_words(tail):
        sentences += 1
    return sentences


def summary_statistics(text):
    """Compute the summary statistics for the speech."""
    words = extract_words(text)
    word_count = len(words)
    letters = sum(word_length(word) for word in words)
    sentences = count_sentences(text)
    return {
        "characters_total": len(text),
        "characters_no_whitespace": sum(1 for ch in text if not ch.isspace()),
        "word_count": word_count,
        "unique_words": len(set(words)),
        "sentence_count": sentences,
        "letters_in_words": letters,
        "average_word_length": letters / word_count if word_count else 0.0,
        "average_sentence_length": word_count / sentences if sentences else 0.0,
    }


def frequency_distribution(counts):
    """Count how many unique words fall into each frequency bucket."""
    rows = []
    for label, low, high in FREQUENCY_BUCKETS:
        in_bucket = [w for w, c in counts.items()
                     if c >= low and (high is None or c <= high)]
        rows.append((label, len(in_bucket)))
    return rows


def top_frequent_words(counts, limit=TOP_WORDS):
    """Return the most frequent words, ties broken alphabetically."""
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]


def word_length(word):
    """Length of a word in letters and digits (hyphens and apostrophes
    inside the word are not counted)."""
    return len(word.replace("'", "").replace("-", ""))


def longest_words(counts, limit=LONGEST_WORDS):
    """Return the longest unique words, ties broken alphabetically."""
    ordered = sorted(counts.items(),
                     key=lambda item: (-word_length(item[0]), item[0]))
    return ordered[:limit]


def make_table(headers, rows, alignments):
    """Build a Unicode box table. alignments is a string of 'l' or 'r'."""
    columns = len(headers)
    widths = [len(str(h)) for h in headers]
    for row in rows:
        for i in range(columns):
            widths[i] = max(widths[i], len(str(row[i])))

    def border(left, middle, right):
        return left + middle.join("\u2500" * (w + 2) for w in widths) + right

    def line(cells):
        parts = []
        for i, cell in enumerate(cells):
            text = str(cell)
            if alignments[i] == "r":
                parts.append(" " + text.rjust(widths[i]) + " ")
            else:
                parts.append(" " + text.ljust(widths[i]) + " ")
        return "\u2502" + "\u2502".join(parts) + "\u2502"

    lines = [border("\u250c", "\u252c", "\u2510"), line(headers),
             border("\u251c", "\u253c", "\u2524")]
    lines.extend(line(row) for row in rows)
    lines.append(border("\u2514", "\u2534", "\u2518"))
    return "\n".join(lines)


def format_report(filename, text):
    """Return the full report as a string."""
    stats = summary_statistics(text)
    words = extract_words(text)
    counts = Counter(words)
    total = stats["word_count"]

    out = []
    out.append("State of the Union Speech Analyzer")
    out.append("File: %s" % filename)
    out.append("")

    out.append("1. Summary Statistics")
    summary_rows = [
        ("Word count", "{:,}".format(stats["word_count"])),
        ("Unique words", "{:,}".format(stats["unique_words"])),
        ("Character count (total, with whitespace)",
         "{:,}".format(stats["characters_total"])),
        ("Character count (excluding whitespace)",
         "{:,}".format(stats["characters_no_whitespace"])),
        ("Sentence count", "{:,}".format(stats["sentence_count"])),
        ("Average word length (characters per word)",
         "%.2f" % stats["average_word_length"]),
        ("Average sentence length (words per sentence)",
         "%.2f" % stats["average_sentence_length"]),
    ]
    out.append(make_table(["Statistic", "Value"], summary_rows, "lr"))
    out.append("")

    out.append("2. Word Frequency Distribution")
    bucket_rows = []
    for label, unique in frequency_distribution(counts):
        share = 100.0 * unique / stats["unique_words"] if stats["unique_words"] else 0
        bucket_rows.append((label, "{:,}".format(unique), "%.1f%%" % share))
    bucket_rows.append(("Total unique words",
                        "{:,}".format(stats["unique_words"]), "100.0%"))
    out.append(make_table(["Times a word occurs", "Unique words",
                           "Share of unique words"], bucket_rows, "lrr"))
    out.append("")

    out.append("Top %d Most Frequent Words" % TOP_WORDS)
    top_rows = []
    for rank, (word, count) in enumerate(top_frequent_words(counts), start=1):
        top_rows.append((rank, word, "{:,}".format(count),
                         "%.2f%%" % (100.0 * count / total)))
    out.append(make_table(["Rank", "Word", "Count", "Percent of words"],
                          top_rows, "rlrr"))
    out.append("")

    out.append("3. Top %d Longest Words" % LONGEST_WORDS)
    long_rows = []
    for rank, (word, count) in enumerate(longest_words(counts), start=1):
        long_rows.append((rank, word, word_length(word), count))
    out.append(make_table(["Rank", "Word", "Length", "Occurrences"],
                          long_rows, "rlrr"))
    out.append("(Length counts letters; a hyphen inside a word is not counted.)")
    return "\n".join(out)


def main(argv):
    if len(argv) > 2 or (len(argv) == 2 and argv[1] in ("-h", "--help")):
        print("Usage: python3 sotu_analyzer.py [speech_file]")
        return 0 if len(argv) == 2 and argv[1] in ("-h", "--help") else 2
    if len(argv) == 2:
        filename = argv[1]
    else:
        # Look for the default file next to this program, then in the
        # current folder, so the program works from any folder.
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            DEFAULT_FILE)
        filename = here if os.path.exists(here) else DEFAULT_FILE
    try:
        text = read_speech(filename)
    except FileNotFoundError:
        print("Error: could not find the file '%s'." % filename)
        return 1
    except UnicodeDecodeError:
        print("Error: '%s' is not a UTF-8 text file." % filename)
        return 1
    if not extract_words(text):
        print("Error: '%s' contains no words." % filename)
        return 1
    print(format_report(os.path.basename(filename), text))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
