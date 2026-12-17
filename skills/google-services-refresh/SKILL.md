---
name: google-services-refresh
description: "Re-verify the google-services skill against today's gog CLI, claude.ai Google connectors, and Google APIs, then update its rules and learnings log. Use when asked to refresh, audit, or check whether the google-services skill is still current, or after a gog upgrade or a new Google connector."
compatibility: "Needs the gog CLI and Python 3.9+. Schema checks need the claude.ai Google connectors loaded in the session."
---

# Refresh google-services

The `google-services` skill encodes lessons that age: gog ships often, Google keeps moving work toward its MCP servers, and the claude.ai connectors gain and change tools. This skill rechecks every claim in `google-services/references/learnings.md` and brings the skill up to date. The run is done when **every row in the log has a status from this run**: confirmed, changed, retired, or aging (could not be rechecked safely).

Paths below are relative to the agent-skills `skills/` directory (the folder that holds both skills).

## 1. Baseline

1. Record today's date and `gog --version`. Compare with the "Current baseline" line at the top of the log.
2. If gog's version changed, read its release notes between the two versions (the gogcli GitHub releases or https://gogcli.sh). Note anything that touches a claim, adds a guard or a safer path, or changes defaults.

## 2. Mechanical checks

Run `google-services-refresh/scripts/check_help_claims.py`. Every `PASS` row is confirmed with the current version. For each `FAIL` or `ERROR`, read the command's `--help` and decide whether the flag moved, was renamed, or is gone.

## 3. Connector schemas

Load the Gmail, Drive, and Calendar connector tools (ToolSearch with `select:` for the ones named in `schema:` rows, plus a keyword search for each connector to list all of its tools). For every `schema:` row, read the tool's description and parameters and confirm the claim. Also list:

- connector tools that send, share, or delete and are not yet named in `google-services/SKILL.md` §2 or in `google-services/scripts/gmail_guard.py` (`CONNECTOR_SENDS`);
- new connectors (for example Docs or Sheets editors) that change the routing in `google-services/SKILL.md` §1.

If a connector is not loaded in this session, mark its rows aging and say so. Connector rows are agent-specific: a Claude session checks the claude.ai connectors, a Codex session checks the Codex plugins (row M6). Run the refresh in each agent the user relies on, or note which side went unchecked.

## 4. Probes, tests, and observations

- `probe:` rows: run them read-only (`--readonly`, `-n`), with the account the user's instructions name.
- `test:` rows create something (a scratch doc, a draft to the user). List them and run only the ones the user approves for this run.
- `observe:` rows have no safe probe. Mark a row aging when its last check is more than 6 months old, and search recent session history for the error text it describes; a recent occurrence reconfirms it.

## 5. Landscape

Search for changes that make a rule obsolete or add a better path: Google's own MCP servers for Workspace, new claude.ai Google connectors, changes to Anthropic's `google-workspace` skill, and Gmail or Drive behavior changes (for example how Gmail web treats text/plain drafts). Cite each source you rely on.

## 6. Update

1. Change the rules in `google-services/SKILL.md` and `references/*.md` to match what you found. Keep rule text free of dates; dates live in the log.
2. In the log: set **Last checked** (date, and version where relevant) on every confirmed row; rewrite changed rows; move retired claims to the Retired table with what replaced them; add rows for new findings, with new IDs; update the baseline line.
3. If send paths changed, update `gmail_guard.py` and its tests. Run both skills' tests: `python3 -m unittest discover -s google-services/scripts -p 'test_*.py'` and the same for `google-services-refresh/scripts`.

## 7. Report

Give the user a table: ID, status (confirmed, changed, retired, aging, new), and a one-line note for anything other than confirmed. List the `test:` rows still unrun and the aging rows. Commit only when the user says so.
