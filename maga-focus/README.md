# MAGA DEV Focus 1.26.0

Portable part of MAGA DEV for Pocket CI. This optional module leaves the Pocket CI action, its version and exit codes unchanged. No background service, network calls or model calls in the Python utility. Requires Python 3.10+.

From this directory run

    python -B skills/maga-focus/scripts/test_focus.py
    python skills/maga-focus/scripts/focus.py triage r1 < sample.jsonl
    python skills/maga-focus/scripts/focus.py api Animals --no-key < public-apis-readme.md
    python skills/maga-focus/scripts/focus.py seo < page.html

Use a local copy of the public-apis README and your own HTML for the last two examples. API results are catalog entries, not uptime or pricing checks. SEO inspects supplied markup only. See [sources](skills/maga-focus/references/origins.md).

The triage input is a separate, redacted JSON Lines projection of one project's findings. Do not pipe raw JUnit XML or Pocket CI JSON directly into it. Group by revision, resource, check and evidence ID. Keep the highest priority status in each group (block, fail, unknown, pass). Use --limit 1 to 20 and --offset for subsequent pages of the same snapshot. A passing sample never overrides the full CI gate.

The sample yields two unique records, one urgent. The outdated record is excluded. No credentials, account integrations or private deployment settings are required.
