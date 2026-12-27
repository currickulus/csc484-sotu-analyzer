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

import json
import os
import re
import sys
import time
from html.parser import HTMLParser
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
    """Build a Unicode box table. alignments is a string of 'l' or 'r'.

    A cell may contain newline characters; it is then drawn on several lines.
    """
    columns = len(headers)
    grid = [[str(h) for h in headers]] + [[str(c) for c in row] for row in rows]
    widths = [0] * columns
    for row in grid:
        for i in range(columns):
            for piece in row[i].split("\n"):
                widths[i] = max(widths[i], len(piece))

    def border(left, middle, right):
        return left + middle.join("\u2500" * (w + 2) for w in widths) + right

    def lines_for(cells):
        split = [str(cell).split("\n") for cell in cells]
        height = max(len(parts) for parts in split)
        result = []
        for n in range(height):
            parts = []
            for i in range(columns):
                text = split[i][n] if n < len(split[i]) else ""
                if alignments[i] == "r":
                    parts.append(" " + text.rjust(widths[i]) + " ")
                else:
                    parts.append(" " + text.ljust(widths[i]) + " ")
            result.append("\u2502" + "\u2502".join(parts) + "\u2502")
        return result

    lines = [border("\u250c", "\u252c", "\u2510")]
    lines.extend(lines_for(headers))
    lines.append(border("\u251c", "\u253c", "\u2524"))
    for row in rows:
        lines.extend(lines_for(row))
    lines.append(border("\u2514", "\u2534", "\u2518"))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Speech archive: scraping Wikisource and caching speeches as text files
# ---------------------------------------------------------------------------

ARCHIVE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "speeches")
INDEX_FILE = os.path.join(ARCHIVE_DIR, "index.json")
PORTAL_URL = ("https://en.wikisource.org/wiki/"
              "Portal:State_of_the_Union_Speeches_by_United_States_Presidents")
API_URL = "https://en.wikisource.org/w/api.php"
PAGE_URL = "https://en.wikisource.org/wiki/"
USER_AGENT = "CSC484-SOTU-Analyzer/1.0 (student coursework project; Python urllib)"

# Bracketed notes that describe the room instead of words the president said.
STAGE_WORDS = ("applause", "laughter", "attendees", "cheers", "chant",
               "at this point", "leaves the podium", "booing", "standing ovation")


class ScrapeError(Exception):
    """Raised when the online archive cannot be read."""


def fetch_url(url):
    """Download a URL and return its text (standard library only)."""
    import urllib.request
    import urllib.error
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, OSError) as error:
        raise ScrapeError("could not download %s (%s)" % (url, error))


def scrape_portal_titles(html_text):
    """Return the Wikisource page titles of the speeches linked on the portal."""
    import urllib.parse
    titles = []
    for link in re.findall(r'href="(?:https://en\.wikisource\.org)?/wiki/([^"#?]+)"',
                           html_text):
        title = urllib.parse.unquote(link).replace("_", " ")
        if ":" in title:          # skip Portal:, Author:, Special: pages
            continue
        if "state of the union" not in title.lower():
            continue
        if title not in titles:
            titles.append(title)
    return titles


VOID_TAGS = {"br", "img", "hr", "meta", "link", "source", "input", "wbr",
             "area", "col", "embed", "param", "track"}
SKIP_TAGS = {"style", "script", "figure", "video", "audio", "table", "sup"}
BLOCK_TAGS = {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li",
              "blockquote", "dd", "dt", "pre", "section", "dl"}


class SpeechHTMLParser(HTMLParser):
    """Pull the speech text and the year/author data out of a Wikisource page.

    Page headers, video players, footnotes, and the license box are marked
    with classes such as "ws-noexport" or "licenseContainer"; those parts are
    skipped so only the speech itself is kept.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.skip_depth = 0
        self.parts = []
        self.meta = {}
        self.meta_id = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        classes = (attributes.get("class") or "").split()
        if attributes.get("id") in ("ws-year", "ws-author", "ws-title"):
            self.meta_id = attributes.get("id")
        if tag in VOID_TAGS:
            if tag == "br" and not self.skip_depth:
                self.parts.append("\n")
            return
        skip = (tag in SKIP_TAGS or "ws-noexport" in classes
                or "licenseContainer" in classes or "noprint" in classes
                or "reference" in classes)
        self.stack.append((tag, skip))
        if skip:
            self.skip_depth += 1
        elif tag in BLOCK_TAGS:
            self.parts.append("\n\n")

    def handle_startendtag(self, tag, attrs):
        if tag == "br" and not self.skip_depth:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                while len(self.stack) > i:
                    closed_tag, skipped = self.stack.pop()
                    if skipped:
                        self.skip_depth -= 1
                    elif closed_tag in BLOCK_TAGS and not self.skip_depth:
                        self.parts.append("\n\n")
                break
        self.meta_id = None

    def handle_data(self, data):
        if self.meta_id:
            self.meta[self.meta_id] = self.meta.get(self.meta_id, "") + data
        if not self.skip_depth:
            self.parts.append(data)


def is_stage_direction(bracketed):
    inner = bracketed.strip("[]").strip().lower()
    return any(word in inner for word in STAGE_WORDS)


def clean_paragraphs(text):
    """Split extracted text into paragraphs and drop notes and stage directions."""
    text = text.replace("\xa0", " ")
    paragraphs = []
    for piece in re.split(r"\n\s*\n", text):
        piece = " ".join(piece.split())
        if not piece:
            continue
        if piece in ("Notes", "References", "Footnotes"):
            break                      # everything after this is footnotes
        piece = re.sub(r"\[[^\]]*\]",
                       lambda m: "" if is_stage_direction(m.group(0)) else m.group(0),
                       piece)
        # Transcript notes such as "(Applause.)" or "(Laughter.)" are not
        # words the president said.
        piece = re.sub(r"\(\s*(applause|laughter|cheers|booing)[^)]*\)", "",
                       piece, flags=re.IGNORECASE)
        piece = " ".join(piece.split())
        if piece:
            paragraphs.append(piece)
    return paragraphs


def parse_speech_page(html_text, page_title):
    """Return (year, president, title, speech text) from a Wikisource page."""
    parser = SpeechHTMLParser()
    parser.feed(html_text)
    parser.close()
    meta = parser.meta
    title = meta.get("ws-title", page_title).strip()
    president = meta.get("ws-author", "").strip()
    # Some author names carry life dates, e.g. "Benjamin Harrison (1833-1901)".
    president = re.sub(r"\s*\(\d{4}-\d{4}\)\s*$", "", president)
    year = meta.get("ws-year", "").strip()
    if not year:
        found = re.search(r"\((1[7-9]\d\d|20\d\d)\)", title)
        year = found.group(1) if found else ""
    if not president:
        president = page_title.split("'s ")[0].split("' ")[0]
    paragraphs = clean_paragraphs("".join(parser.parts))
    return year, president, title, "\n\n".join(paragraphs) + "\n"


def president_slug(president):
    slug = president.lower().replace(".", "")
    slug = re.sub(r"[^a-z0-9]+", "_", slug).strip("_")
    return slug or "unknown"


def load_index():
    """Return the saved list of speeches, or an empty list."""
    if not os.path.exists(INDEX_FILE):
        return []
    with open(INDEX_FILE, "r", encoding="utf-8") as index_file:
        return json.load(index_file)


def save_index(index):
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    with open(INDEX_FILE, "w", encoding="utf-8") as index_file:
        json.dump(index, index_file, indent=1, ensure_ascii=False)


def cached_path(entry):
    return os.path.join(ARCHIVE_DIR, entry["file"])


def is_cached(entry):
    return os.path.exists(cached_path(entry))


def build_index(verbose=True):
    """Scrape the portal for every speech and record year, president, and page."""
    import urllib.parse
    if verbose:
        print("Scraping the State of the Union index from Wikisource...")
    titles = scrape_portal_titles(fetch_url(PORTAL_URL))
    if not titles:
        raise ScrapeError("no speeches were found on the index page")
    old = {entry["page"]: entry for entry in load_index()}
    index = []
    used_files = set()
    for number, title in enumerate(titles, start=1):
        if title in old:
            year, president = old[title]["year"], old[title]["president"]
            display = old[title]["title"]
        else:
            query = urllib.parse.urlencode({
                "action": "parse", "page": title, "prop": "text",
                "format": "json", "formatversion": "2",
                "disableeditsection": "1", "redirects": "1"})
            data = json.loads(fetch_url(API_URL + "?" + query))
            if "parse" not in data:
                continue
            year, president, display, _ = parse_speech_page(data["parse"]["text"], title)
            time.sleep(0.1)
        if not year:
            continue
        base = "%s_%s" % (year, president_slug(president))
        filename = base + ".txt"
        suffix = 2
        while filename in used_files:
            filename = "%s_%d.txt" % (base, suffix)
            suffix += 1
        used_files.add(filename)
        index.append({"year": int(year), "president": president, "title": display,
                      "page": title, "file": filename})
        if verbose and number % 25 == 0:
            print("  read %d of %d speech pages" % (number, len(titles)))
    index.sort(key=lambda e: (e["year"], e["president"]))
    save_index(index)
    if verbose:
        print("Index saved: %d speeches, %d-%d, in %s"
              % (len(index), index[0]["year"], index[-1]["year"], INDEX_FILE))
    return index


def get_index(verbose=True):
    index = load_index()
    if not index:
        index = build_index(verbose)
    return index


def download_speech(entry, force=False, verbose=True):
    """Download one speech and save it as a text file in speeches/."""
    import urllib.parse
    path = cached_path(entry)
    if os.path.exists(path) and not force:
        return path
    query = urllib.parse.urlencode({
        "action": "parse", "page": entry["page"], "prop": "text",
        "format": "json", "formatversion": "2",
        "disableeditsection": "1", "redirects": "1"})
    data = json.loads(fetch_url(API_URL + "?" + query))
    if "parse" not in data:
        raise ScrapeError("the page '%s' could not be read" % entry["page"])
    _, _, _, text = parse_speech_page(data["parse"]["text"], entry["page"])
    if not extract_words(text):
        raise ScrapeError("no speech text was found on '%s'" % entry["page"])
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as speech_file:
        speech_file.write(text)
    if verbose:
        print("Downloaded %d %s -> speeches/%s" % (entry["year"], entry["president"],
                                                   entry["file"]))
    return path


def scrape_all(force=False):
    """Download every speech in the index into speeches/."""
    index = get_index()
    downloaded = already = failed = 0
    for entry in index:
        if is_cached(entry) and not force:
            already += 1
            continue
        try:
            download_speech(entry, force=force)
            downloaded += 1
            time.sleep(0.1)
        except ScrapeError as error:
            failed += 1
            print("  Failed: %d %s: %s" % (entry["year"], entry["president"], error))
    print("Done: %d downloaded, %d already cached, %d failed, %d speeches in the index."
          % (downloaded, already, failed, len(index)))
    return 0 if failed == 0 else 1


def speech_label(entry):
    return "%d %s" % (entry["year"], entry["president"])


def find_speeches(index, year, president=None):
    """Find speeches for a year, optionally narrowed by (part of) a president's name."""
    matches = [e for e in index if e["year"] == year]
    if president:
        needle = president.lower().replace("teddy", "theodore")
        matches = [e for e in matches if needle in e["president"].lower()]
    return matches


def choose_speech(index, year, president=None):
    """Return one speech entry, or raise ValueError with a helpful message."""
    matches = find_speeches(index, year, president)
    if not matches:
        raise ValueError("no State of the Union speech was found for %s%s."
                         % (year, " and president '%s'" % president if president else ""))
    if len(matches) > 1:
        lines = ["%d speeches are dated %s:" % (len(matches), year)]
        for e in matches:
            lines.append("  %s, %s (file speeches/%s)"
                         % (speech_label(e), e["title"], e["file"]))
        lines.append("Add --president NAME to choose one, or use --file speeches/FILE.")
        raise ValueError("\n".join(lines))
    return matches[0]


def load_entry_text(entry):
    """Make sure the speech is cached, then read it from its text file."""
    if not is_cached(entry):
        download_speech(entry)
    return read_speech(cached_path(entry))


def list_speeches(index, search=None):
    """Print the index as a table, optionally filtered by president or year."""
    rows = []
    for entry in index:
        if search:
            needle = search.lower().replace("teddy", "theodore")
            if needle not in entry["president"].lower() and needle != str(entry["year"]):
                continue
        rows.append((entry["year"], entry["president"], entry["title"],
                     "speeches/" + entry["file"] if is_cached(entry) else "-"))
    print("State of the Union speeches on Wikisource: %d in the index, %d cached locally"
          % (len(index), sum(1 for e in index if is_cached(e))))
    print(make_table(["Year", "President", "Title", "Cached file"], rows, "rl ll".replace(" ", "")))
    if search and not rows:
        print("No speeches match '%s'." % search)


# ---------------------------------------------------------------------------
# Reports: one speech, and two speeches side by side
# ---------------------------------------------------------------------------

COMPARE_TOP_WORDS = 15

# Common words left out when looking for each speech's distinctive vocabulary.
STOP_WORDS = set("""
a about above after again against all also am an and any are as at be because
been before being below between both but by can could did do does doing down
during each every few for from further had has have having he her here hers
him his how i if in into is it its itself just me more most must my no nor not
now of off on once only or other our ours out over own same she should so some
such than that the their theirs them then there these they this those through
to too under until up upon us very was we were what when where which while who
whom why will with would you your yours shall may might one upon let us it's
""".split())


def display_path(filename):
    """Show a path relative to the program folder when the file is inside it."""
    base = os.path.dirname(os.path.abspath(__file__))
    full = os.path.abspath(filename)
    if full.startswith(base + os.sep):
        return os.path.relpath(full, base)
    return filename


def format_report(filename, text, heading=None):
    """Return the full report for one speech as a string."""
    stats = summary_statistics(text)
    words = extract_words(text)
    counts = Counter(words)
    total = stats["word_count"]

    out = []
    out.append("State of the Union Speech Analyzer")
    if heading:
        out.append("Speech: %s" % heading)
    out.append("File: %s" % display_path(filename))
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


def lexical_richness(stats):
    """Unique words divided by all words, as a percentage (type-token ratio)."""
    if not stats["word_count"]:
        return 0.0
    return 100.0 * stats["unique_words"] / stats["word_count"]


def signed_int(value):
    return "{:+,}".format(value)


def signed_float(value):
    return "{:+.2f}".format(value)


def wrap_words(words, width=44):
    """Join words with commas and wrap them into lines no wider than width."""
    lines = []
    current = ""
    for word in words:
        piece = word if not current else current + ", " + word
        if len(piece) > width and current:
            lines.append(current + ",")
            current = word
        else:
            current = piece
    if current:
        lines.append(current)
    return "\n".join(lines) if lines else "(none)"


def distinctive_words(counts_a, counts_b, limit=10):
    """Content words used much more in speech A than in speech B.

    Each word is scored by its rate per 1,000 words in A minus its rate in B.
    """
    total_a = sum(counts_a.values()) or 1
    total_b = sum(counts_b.values()) or 1
    scored = []
    for word, count in counts_a.items():
        if word in STOP_WORDS or not word.isalpha() or len(word) < 3:
            continue
        rate_a = 1000.0 * count / total_a
        rate_b = 1000.0 * counts_b.get(word, 0) / total_b
        scored.append((rate_a - rate_b, count, word))
    scored.sort(key=lambda item: (-item[0], -item[1], item[2]))
    return [word for _, _, word in scored[:limit]]


def format_comparison(label_a, file_a, text_a, label_b, file_b, text_b):
    """Return a side-by-side comparison of two speeches as a string."""
    stats_a = summary_statistics(text_a)
    stats_b = summary_statistics(text_b)
    counts_a = Counter(extract_words(text_a))
    counts_b = Counter(extract_words(text_b))

    out = []
    out.append("State of the Union Speech Comparison")
    out.append("Speech A: %s   (file: %s)" % (label_a, file_a))
    out.append("Speech B: %s   (file: %s)" % (label_b, file_b))
    out.append("")

    out.append("1. Summary Statistics Side by Side")
    metrics = [
        ("Word count", "word_count", "int"),
        ("Unique words", "unique_words", "int"),
        ("Character count (total)", "characters_total", "int"),
        ("Character count (no whitespace)", "characters_no_whitespace", "int"),
        ("Sentence count", "sentence_count", "int"),
        ("Average word length", "average_word_length", "float"),
        ("Average sentence length", "average_sentence_length", "float"),
        ("Lexical richness (%)", None, "rich"),
    ]
    rows = []
    for name, key, kind in metrics:
        if kind == "rich":
            a, b = lexical_richness(stats_a), lexical_richness(stats_b)
        else:
            a, b = stats_a[key], stats_b[key]
        if kind == "int":
            rows.append((name, "{:,}".format(a), "{:,}".format(b), signed_int(b - a)))
        else:
            rows.append((name, "%.2f" % a, "%.2f" % b, signed_float(b - a)))
    out.append(make_table(["Metric", "A: " + label_a, "B: " + label_b,
                           "Difference (B - A)"], rows, "lrrr"))
    out.append("Lexical richness = unique words / word count x 100.")
    out.append("")

    out.append("2. Word Frequency Distribution Side by Side")
    buckets_a = frequency_distribution(counts_a)
    buckets_b = frequency_distribution(counts_b)
    rows = []
    for (label, na), (_, nb) in zip(buckets_a, buckets_b):
        rows.append((label, "{:,}".format(na), "{:,}".format(nb)))
    rows.append(("Total unique words", "{:,}".format(len(counts_a)),
                 "{:,}".format(len(counts_b))))
    out.append(make_table(["Times a word occurs", "A: unique words",
                           "B: unique words"], rows, "lrr"))
    out.append("")

    out.append("Top %d Most Frequent Words Side by Side" % COMPARE_TOP_WORDS)
    top_a = top_frequent_words(counts_a, COMPARE_TOP_WORDS)
    top_b = top_frequent_words(counts_b, COMPARE_TOP_WORDS)
    rows = []
    for rank, ((wa, ca), (wb, cb)) in enumerate(zip(top_a, top_b), start=1):
        rows.append((rank, wa, "{:,}".format(ca), wb, "{:,}".format(cb)))
    out.append(make_table(["Rank", "A: word", "A: count", "B: word", "B: count"],
                          rows, "rlrlr"))
    out.append("")

    out.append("Shared and Distinctive Vocabulary")
    shared = sorted(set(counts_a) & set(counts_b))
    content_shared = [w for w in shared if w not in STOP_WORDS and w.isalpha()
                      and len(w) >= 3]
    content_shared.sort(key=lambda w: (-(counts_a[w] + counts_b[w]), w))
    rows = [
        ("Shared vocabulary (words in both)", "{:,} words".format(len(shared))),
        ("Only in A", "{:,} words".format(len(set(counts_a) - set(counts_b)))),
        ("Only in B", "{:,} words".format(len(set(counts_b) - set(counts_a)))),
        ("Most-used shared content words", wrap_words(content_shared[:12])),
        ("Distinctive to A", wrap_words(distinctive_words(counts_a, counts_b))),
        ("Distinctive to B", wrap_words(distinctive_words(counts_b, counts_a))),
    ]
    table = make_table(["Vocabulary", "Words"], rows, "ll")
    out.append(table)
    out.append("")

    out.append("3. Top %d Longest Words Side by Side" % LONGEST_WORDS)
    long_a = longest_words(counts_a)
    long_b = longest_words(counts_b)
    rows = []
    for rank, ((wa, ca), (wb, cb)) in enumerate(zip(long_a, long_b), start=1):
        rows.append((rank, wa, word_length(wa), wb, word_length(wb)))
    out.append(make_table(["Rank", "A: word", "A: length", "B: word", "B: length"],
                          rows, "rlrlr"))
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Command line and interactive menu
# ---------------------------------------------------------------------------

USAGE = """Usage:
  python3 sotu_analyzer.py                     interactive menu (or sotu_speech.txt)
  python3 sotu_analyzer.py --file FILE         analyze a speech text file
  python3 sotu_analyzer.py --list [SEARCH]     list speeches by year and president
  python3 sotu_analyzer.py --year YEAR [--president NAME]
                                               analyze one speech (downloads it if needed)
  python3 sotu_analyzer.py --compare YEAR1 YEAR2 [--president NAME1 NAME2]
                                               compare two speeches side by side
  python3 sotu_analyzer.py --download YEAR     download one speech into speeches/
  python3 sotu_analyzer.py --scrape-all        download every speech into speeches/
  python3 sotu_analyzer.py --refresh-index     re-scrape the list of speeches
"""


def analyze_file(filename, heading=None):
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
    print(format_report(filename, text, heading))
    return 0


def default_file():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), DEFAULT_FILE)
    return here if os.path.exists(here) else DEFAULT_FILE


def parse_year(text):
    text = text.strip()
    if not re.fullmatch(r"\d{4}", text):
        raise ValueError("'%s' is not a four-digit year." % text)
    return int(text)


def analyze_year(year_text, president=None):
    index = get_index(verbose=False)
    entry = choose_speech(index, parse_year(year_text), president)
    load_entry_text(entry)
    return analyze_file(cached_path(entry),
                        heading="%s - %s" % (speech_label(entry), entry["title"]))


def compare_years(year_a, year_b, president_a=None, president_b=None):
    index = get_index(verbose=False)
    entry_a = choose_speech(index, parse_year(year_a), president_a)
    entry_b = choose_speech(index, parse_year(year_b), president_b)
    text_a = load_entry_text(entry_a)
    text_b = load_entry_text(entry_b)
    print(format_comparison(speech_label(entry_a), "speeches/" + entry_a["file"], text_a,
                            speech_label(entry_b), "speeches/" + entry_b["file"], text_b))
    return 0


def ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        return "q"


def pick_from_matches(matches):
    """Let the user choose when a year has more than one speech."""
    if len(matches) == 1:
        return matches[0]
    for number, entry in enumerate(matches, start=1):
        print("  %d) %s - %s" % (number, speech_label(entry), entry["title"]))
    choice = ask("Choose a number: ")
    if choice.isdigit() and 1 <= int(choice) <= len(matches):
        return matches[int(choice) - 1]
    raise ValueError("that choice is not on the list.")


def ask_for_speech(index, prompt):
    answer = ask(prompt)
    year_match = re.search(r"\d{4}", answer)
    if year_match:
        year = int(year_match.group(0))
        name = answer.replace(year_match.group(0), "").strip() or None
        matches = find_speeches(index, year, name)
    else:
        needle = answer.lower().replace("teddy", "theodore")
        matches = [e for e in index if needle and needle in e["president"].lower()]
        if matches:
            print("Speeches by presidents matching '%s':" % answer)
            for entry in matches:
                print("  %d  %s" % (entry["year"], entry["president"]))
            return ask_for_speech(index, "Type the year you want: ")
    if not matches:
        raise ValueError("no speech matches '%s'." % answer)
    return pick_from_matches(matches)


def interactive_menu():
    print("State of the Union Speech Analyzer")
    print("Speeches are scraped from Wikisource and cached in the speeches/ folder.")
    while True:
        print()
        print("  1) List all speeches (year and president)")
        print("  2) Search by president or year")
        print("  3) Analyze one speech")
        print("  4) Compare two speeches")
        print("  5) Analyze a speech text file")
        print("  6) Download every speech into speeches/")
        print("  q) Quit")
        choice = ask("Choose an option: ").lower()
        try:
            if choice == "q" or choice == "":
                print("Goodbye.")
                return 0
            index = None if choice == "5" else get_index(verbose=True)
            if choice == "1":
                list_speeches(index)
            elif choice == "2":
                list_speeches(index, ask("President name or year: "))
            elif choice == "3":
                entry = ask_for_speech(index, "Year (or president name): ")
                load_entry_text(entry)
                analyze_file(cached_path(entry),
                             "%s - %s" % (speech_label(entry), entry["title"]))
            elif choice == "4":
                first = ask_for_speech(index, "First speech - year (or president): ")
                second = ask_for_speech(index, "Second speech - year (or president): ")
                text_a = load_entry_text(first)
                text_b = load_entry_text(second)
                print(format_comparison(
                    speech_label(first), "speeches/" + first["file"], text_a,
                    speech_label(second), "speeches/" + second["file"], text_b))
            elif choice == "5":
                analyze_file(ask("File name [sotu_speech.txt]: ") or default_file())
            elif choice == "6":
                scrape_all()
            else:
                print("Please choose 1-6 or q.")
        except (ValueError, ScrapeError) as error:
            print("Error: %s" % error)


def main(argv):
    args = argv[1:]
    try:
        if not args:
            if sys.stdin.isatty():
                return interactive_menu()
            return analyze_file(default_file())
        if args[0] in ("-h", "--help"):
            print(USAGE)
            return 0
        if args[0] in ("-i", "--interactive", "--menu"):
            return interactive_menu()
        if args[0] == "--file" and len(args) == 2:
            return analyze_file(args[1])
        if args[0] == "--list" and len(args) <= 2:
            list_speeches(get_index(), args[1] if len(args) == 2 else None)
            return 0
        if args[0] == "--refresh-index":
            build_index()
            return 0
        if args[0] == "--scrape-all":
            return scrape_all(force="--force" in args)
        if args[0] == "--download" and len(args) >= 2:
            index = get_index(verbose=False)
            president = None
            if "--president" in args:
                president = " ".join(args[args.index("--president") + 1:])
            entry = choose_speech(index, parse_year(args[1]), president)
            download_speech(entry)
            return 0
        if args[0] in ("--year", "--compare"):
            rest = args[1:]
            presidents = []
            if "--president" in rest:
                k = rest.index("--president")
                presidents = rest[k + 1:]
                rest = rest[:k]
            if args[0] == "--year" and len(rest) == 1:
                return analyze_year(rest[0], presidents[0] if presidents else None)
            if args[0] == "--compare" and len(rest) == 2:
                pa = presidents[0] if len(presidents) > 0 else None
                pb = presidents[1] if len(presidents) > 1 else None
                return compare_years(rest[0], rest[1], pa, pb)
        if len(args) == 1 and not args[0].startswith("-"):
            return analyze_file(args[0])     # plain file name, as before
        print(USAGE)
        return 2
    except (ValueError, ScrapeError) as error:
        print("Error: %s" % error)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
