# State of the Union Speech Analyzer

CSC484: Advanced Topics in Software Development with Python
Critical Thinking Assignment (85 points): State of the Union Speeches
Thomas Dewing, CSU Global

## What it does

The program reads a State of the Union speech from a text file and prints
the results in aligned tables:

1. **Summary statistics**: word count, unique words, character count
   (total, and excluding whitespace), sentence count, average word length
   (letters per word), and average sentence length (words per sentence).
2. **Word frequency distribution**: how many unique words occur 1 time,
   2-5, 6-10, 11-25, 26-50, and 51+ times, followed by the 25 most
   frequent words with their counts and share of all words.
3. **Top ten longest words**: rank, word, length, and occurrences.

## The speech

Franklin D. Roosevelt, "Annual Message to Congress on the State of the
Union" (the "Four Freedoms" address), January 6, 1941.
Source: Miller Center, University of Virginia,
https://millercenter.org/the-presidency/presidential-speeches/january-6-1941-state-union-four-freedoms
Saved as `sotu_speech.txt` (plain text, UTF-8).

## How to run

    python3 sotu_analyzer.py                 # analyzes sotu_speech.txt
    python3 sotu_analyzer.py other_file.txt  # analyzes another speech
    python3 -m unittest -v                   # runs the unit tests

Only Python 3 and its standard library are needed.

## Files

- pseudocode.txt - the pseudocode written before coding
- sotu_analyzer.py - the analyzer program
- sotu_speech.txt - the speech text
- test_sotu_analyzer.py - unit tests (Python unittest)
- README.md - this file

## Counting rules

- A word is a run of letters or digits. An apostrophe or hyphen between
  letters stays inside the word ("nation's", "old-age"). Words are
  compared in lower case.
- Word length counts letters and digits; an apostrophe or hyphen inside a
  word is not counted.
- A sentence ends at ".", "!", or "?". Periods in abbreviations such as
  "Mr." and "U.S." and decimal points are not sentence endings.
