# Security

## Reporting a problem

Please do not open a public issue for a security problem. Use GitHub's private "Report a vulnerability" on this repository's Security tab, or write to the maintainer, Ajay, at hello@openjetty.ai. Say what you found, how to reproduce it, and what it lets someone do.

## What you should know before running it

**Your records stay on your machine.** Correlate reads the CSV files your study file names and writes a report page and a results file. It opens no network connection, calls no model and sends nothing anywhere. `tests/test_boundary.py` checks that the engine imports nothing beyond the standard library and its four declared dependencies.

**The report holds facts about your records.** Counts, rates, dates and estimates; not individual rows. Treat it, and `results.json`, as you would a summary of the records themselves.

**The report runs no code.** It is one HTML file with no scripts and no outside files (`tests/test_demo.py` checks there is no `<script>`). Text from your data, such as column names and category levels, is escaped before it is written into the page.

**A study file can point at any file you can read.** Paths are relative to the study file, but `../` is allowed. Do not run a study file from someone you do not trust without reading it.

**Packs are code.** A pack is a Python package you install, and it runs with your rights. Install packs only from sources you trust, as with any Python package.

**Large files.** CSV files are read whole into memory. A very large file can use a lot of memory; there is no cap.

**Dependencies.** `numpy`, `pandas`, `scipy`, `statsmodels`, pinned in `requirements.lock` and kept current by Dependabot.

## Supported versions

Only the latest release gets fixes.
