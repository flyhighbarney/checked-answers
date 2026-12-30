# Text used in this project

The passages come from 29 public pages about sleep, listed in `sources.json` with each publisher's reuse terms and credit line. Terms were read on December 30, 2026.

- **NHLBI, CDC, NCCIH:** their own pages say the text is in the public domain unless marked otherwise. CDC says "most" of it is, and asks for credit, a no-endorsement note and no change to the meaning.
- **MedlinePlus was not used.** Some of its content is licensed from other companies.
- **NINDS and NIA were not used.** Their pages refused automated reading, so their terms could not be checked.

Pictures, videos and captions were left out, because some of them are licensed. Pop-up word definitions, menus and reference lists were also left out. The remaining sentences are unchanged, only cut into passages of up to 130 words.

These agencies did not review or endorse this project. The original pages are free on their websites, and may have changed since the download.

`python scripts/build_corpus.py` builds `passages.jsonl`. Add `--refresh` to download the pages again. That can change passage ids, so the test questions would need checking again.
