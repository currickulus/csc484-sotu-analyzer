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

It can also **scrape every State of the Union address** (1790-2026) from
Wikisource, save each one as a text file in `speeches/`, let the user
**select a speech by year** (or by president), and **compare two speeches
side by side**, for example Theodore Roosevelt in 1901 and Barack Obama in
2015, or Franklin D. Roosevelt in 1941 and Donald Trump in 2020. The
comparison shows the summary statistics with a difference column, the
frequency distribution, the top frequent words, shared and distinctive
vocabulary, and the top ten longest words of both speeches.

## The speeches

- `sotu_speech.txt`: Franklin D. Roosevelt, "Annual Message to Congress on
  the State of the Union" (the "Four Freedoms" address), January 6, 1941.
  Source: Miller Center, University of Virginia,
  https://millercenter.org/the-presidency/presidential-speeches/january-6-1941-state-union-four-freedoms
- `speeches/`: every State of the Union address from 1790 to 2026 (240
  speeches), scraped from the Wikisource portal
  https://en.wikisource.org/wiki/Portal:State_of_the_Union_Speeches_by_United_States_Presidents
  and cached as `speeches/<year>_<president>.txt`. `speeches/index.json`
  lists each speech's year, president, title, and Wikisource page.
  Page headers, footnotes, license text, and stage directions such as
  "[Applause]" are removed when a speech is saved.

## How to run

    python3 sotu_analyzer.py                     # menu in a terminal; otherwise sotu_speech.txt
    python3 sotu_analyzer.py --menu              # interactive menu
    python3 sotu_analyzer.py --file FILE         # analyze any speech text file
    python3 sotu_analyzer.py sotu_speech.txt     # same, with a plain file name
    python3 sotu_analyzer.py --list [SEARCH]     # list speeches by year and president
    python3 sotu_analyzer.py --year 1941         # analyze one year (downloads it if needed)
    python3 sotu_analyzer.py --year 1953 --president Eisenhower
    python3 sotu_analyzer.py --compare 1901 2015 # Teddy Roosevelt vs. Obama
    python3 sotu_analyzer.py --compare 1941 2020 # FDR vs. Trump
    python3 sotu_analyzer.py --scrape-all        # download every speech into speeches/
    python3 sotu_analyzer.py --refresh-index     # re-scrape the list of speeches
    python3 -m unittest -v                       # run the unit tests

Only Python 3 and its standard library are needed. Scraping needs an
internet connection; analyzing cached speeches does not.

## Files

- pseudocode.txt - the pseudocode written before coding
- sotu_analyzer.py - the analyzer, scraper, menu, and comparison
- sotu_speech.txt - the 1941 speech text
- speeches/ - cached speeches and the index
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
- Lexical richness is the number of unique words divided by the word
  count, times 100.
