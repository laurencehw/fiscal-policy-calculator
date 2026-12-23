# The Ask assistant's notes

Each Markdown file here is a short note on one subject, such as CBO's baseline, the
2017 tax law or the Social Security trustees' report. The assistant searches the
notes before it searches the web, and it repeats to visitors what they say, with
their links as its sources. The search code is
`fiscal_model/assistant/knowledge_search.py`. This guide is not searched.

## What a note looks like

```markdown
---
source: https://www.cbo.gov/publication/61882
title: The Budget and Economic Outlook 2026 to 2036 (CBO, February 2026)
org: CBO
year: 2026
keywords: [cbo, baseline, primary deficit, primary balance, debt to gdp]
---

# CBO's February 2026 baseline

## Projected deficits, debt and interest, FY2027-2036

- Deficits add up to **\$24.4 trillion**
  ([Congressional Budget Office, February 2026](https://www.cbo.gov/publication/61882)).
```

`source` is the document the note relies on most, and `year` is when it came out. The
assistant uses the year to say how old a figure is.

## Rules for the text

1. Open the source and read the figure there. Don't take a figure from memory, from a
   search engine's summary or from another note.
2. Put the link right after the figure, in the same section, as
   `([Organization, month and year](address))`. The search returns single sections, so
   a link at the top of the note doesn't travel with a figure further down. The
   assistant may cite any link printed in a section it was given.
3. Give each section a heading that says, in a reader's words, which question it
   answers. People who asked which tax breaks cost the most didn't get a section
   called "The largest lines". They do now that it is called "The tax breaks that cost
   the most".
4. Keep a section under 1,800 characters. The search returns whole sections, and it
   cuts a longer one.
5. List other names for the subject in `keywords`, such as "primary balance" beside
   "primary deficit", abbreviations and the names of bills. Keywords help to find the
   note. They don't help to choose a section inside it.
6. Leave out opinions that the source doesn't hold.
7. Describe this calculator only after reading its code or running it. Pin a figure
   that comes from it in `tests/test_knowledge_figures.py`, so that the test fails
   when the score moves.
8. Write a dollar sign as `\$`. The older Streamlit app reads two plain ones as the
   ends of a formula.

## The list of links

Every outside link in the notes is listed in
`fiscal_model/data_files/assistant/note_links.csv`, with the page's title, publisher and
date, and the day somebody last opened it. Add a line when you add a link, in
alphabetical order, and take the line out when the last note stops using it.
`tests/test_knowledge_search.py` compares the two.

## Starting a note

`scripts/refresh_knowledge.py` fetches a page the way the assistant does. It writes a
file with the lines at the top filled in and the page's text below, for you to read and
replace:

```bash
python scripts/refresh_knowledge.py \
    --url https://taxfoundation.org/carbon-tax/ --slug carbon_tax \
    --title "What the page is called" --org "Tax Foundation" --year 2019 \
    --keywords "carbon tax, emissions, climate"
```

It only reaches the sites listed in `fiscal_model/assistant/sources.py`.

cbo.gov and ssa.gov often answer a script with 403. Open those pages in a browser and
write the note by hand.

To see what a question brings back:

```bash
python -c "
from fiscal_model.assistant.knowledge_search import KnowledgeSearcher
for hit in KnowledgeSearcher('fiscal_model/assistant/knowledge').search('your question'):
    print(hit['title'], hit['excerpt'], sep='\n', end='\n\n')
"
```

## When to update

- CBO publishes a new budget outlook. `docs/BASELINE_ROLLOVER.md` lists everything else
  that changes on that day.
- CBO publishes a long-term outlook, or the Social Security and Medicare trustees
  report.
- The Joint Committee on Taxation publishes its yearly list of tax expenditures, or the
  IRS its brackets and contribution limits for the next year.
- A large tax or spending law passes, or tariffs change.
- This calculator's scores or methods change.
