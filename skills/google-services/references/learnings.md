# Learnings log

Every claim the skill relies on, with when it was learned, how it was established, and how to recheck it. Google's APIs, the gog CLI, and the claude.ai connectors all change, so a claim is only as good as its last check. The `google-services-refresh` skill walks this file.

Current baseline: gog v0.48.3 (2026-12-05 build); claude.ai Gmail, Drive, and Calendar connectors as of 2026-12-09.

## Columns

- **ID**: stable; cite it in commit messages when a rule changes. Never reuse a retired ID.
- **Rule in**: the file and section that depends on the claim.
- **First seen**: when the behavior was first observed or recorded, with the tool version when known.
- **Evidence**: `observed` (a real failure or success during work), `help` (gog's `--help` text), `schema` (a connector tool's description or parameters), `docs` (vendor documentation), `test` (a deliberate experiment).
- **Last checked**: date and version of the most recent confirmation.
- **Recheck**: how to confirm it again. `help:` entries are checked mechanically by `google-services-refresh/scripts/check_help_claims.py` and use the form ``help: `gog <command> --help` has `<text>` ``. `schema:` means read the named connector tool's description. `probe:` is a safe read-only command. `observe:` means no safe probe exists; reconfirm only from real use, and treat the claim as aging.

## Accounts, auth, and gog in general

| ID | Claim | Rule in | First seen | Evidence | Last checked | Recheck |
|---|---|---|---|---|---|---|
| A1 | A resource visible to one account returns "not found" / 404 / 403 to another, so a missing file usually means the wrong account | SKILL §1 | 2026-06 | observed (about 15 times) | 2026-12-01 | observe: recurring in sessions |
| A2 | The claude.ai Google connectors are signed into one fixed account and cannot see other accounts | SKILL §1 | 2026-06 | observed | 2026-12-09 | probe: ask the user which account the connectors use; a search for a known other-account file returns nothing |
| A3 | `gog auth list` shows each account and its authorized services | SKILL §1 | 2026-06 | observed | 2026-12-09, v0.48.3 | probe: `gog auth list` |
| A4 | `--readonly` blocks mutating requests at runtime | SKILL §1 | 2026-11 | help | 2026-12-09, v0.48.3 | help: `gog --help` has `Block mutating API requests at runtime` |
| A5 | A token missing a service's scope fails with `403 insufficientPermissions` | SKILL §1, §5 | 2026-07-06 | observed | 2026-10-26 | observe |
| A6 | With granular consent the scope checkboxes start unticked; an un-ticked consent passes auth but every call fails with 403 | SKILL §5 | 2026-07-06 | observed | 2026-07-06 | observe: next re-auth |
| A7 | `gog auth add` takes `--services` and `--force-consent`, and is a browser flow the agent cannot finish | SKILL §5 | 2026-07-06 | help, observed | 2026-12-09, v0.48.3 | help: `gog auth add --help` has `--force-consent` |
| A8 | Expired tokens show `invalid_grant`; a locked macOS keychain shows a keyring timeout or "refresh token missing" | SKILL §5 | 2026-10-28 | observed | 2026-12-06 | observe |
| A9 | `--gmail-no-send` blocks Gmail send operations for that call | SKILL §2 | 2026-12-09 | help | 2026-12-09, v0.48.3 | help: `gog --help` has `--gmail-no-send` |
| A10 | `gog config no-send set <account>` blocks sends for an account persistently | README | 2026-12-09 | help | 2026-12-09, v0.48.3 | help: `gog config no-send --help` has `Block Gmail send operations for an account` |
| A11 | `--wrap-untrusted` marks fetched text in JSON output as untrusted | SKILL §2 | 2026-12-09 | help | 2026-12-09, v0.48.3 | help: `gog --help` has `--wrap-untrusted` |
| A12 | `-n` / `--dry-run` prints intended actions without making changes | SKILL §2 | 2026-09 | help | 2026-12-09, v0.48.3 | help: `gog --help` has `--dry-run` |
| A13 | `--no-input` makes prompts fail instead of hang | SKILL §3 | 2026-12-05 | help, observed | 2026-12-09, v0.48.3 | help: `gog --help` has `--no-input` |
| A14 | Flags differ between subcommands; guessed flags were the most common gog error | SKILL §3 | 2026-07 | observed (about 10 times) | 2026-12-09 | observe |
| A15 | A flag value that starts with `-` parses as a flag unless written `--flag="- value"` | SKILL §3 | 2026-06-14 | observed | 2026-06-14 | probe: `gog docs format --help` then a `-n` run with `--match "- x"` |
| A16 | Long threads and docs read through a connector can exceed the tool-result limit | SKILL §3 | 2026-10-19 | observed | 2026-10-28 | observe |
| A17 | `gog api call` calls any Discovery-described Google API method with gog's accounts; non-read methods need `--allow-write` | SKILL.md section 1; docs.md (Write) | 2026-12-14, v0.48.x | observed, help | 2026-12-17, v0.49.0 | help: `gog api call --help` has `--allow-write` |

## Gmail

| ID | Claim | Rule in | First seen | Evidence | Last checked | Recheck |
|---|---|---|---|---|---|---|
| G1 | A text/plain-only draft opens in Gmail web's Plain text mode, and Gmail hard-wraps lines at about 70 characters on Send | SKILL §4 | 2026-12-09 | observed, test | 2026-12-09 | test: create a text/plain draft to yourself, open it in Gmail web, check the compose mode |
| G2 | A multipart/alternative draft with an HTML part opens in rich text mode and is not wrapped | SKILL §4 | 2026-12-09 | test | 2026-12-09 | test: `scripts/gmail-draft.py` to yourself, then inspect raw MIME |
| G3 | gog's `--html-from-text` exists so Gmail web reflows paragraphs | SKILL §4 | 2026-12-09 | help | 2026-12-09, v0.48.3 | help: `gog gmail drafts create --help` has `--html-from-text` |
| G4 | `gog gmail drafts create` takes `--body-html-file` alongside `--body-file` | SKILL §4 | 2026-12-09 | help | 2026-12-09, v0.48.3 | help: `gog gmail drafts create --help` has `--body-html-file` |
| G5 | gog sends through `gmail send`, `reply`, `reply-all`, `forward`, `autoreply`, and `drafts send` | SKILL §2 | 2026-12-09 | help | 2026-12-09, v0.48.3 | help: `gog gmail --help` has `autoreply` |
| G15 | `gog gmail drafts create` and `update` take a repeatable `--attach`; on `update` it replaces existing attachments and omitting it keeps them | SKILL §4 | 2026-12-09 | help | 2026-12-09, v0.48.3 | help: `gog gmail drafts update --help` has `omitting --attach preserves the draft's existing attachments` |
| G16 | A draft with attachments comes back as multipart/mixed holding the multipart/alternative body plus each file, and decoded sizes match the originals | SKILL §4 | 2026-12-09 | test | 2026-12-09, v0.48.3 | test: `scripts/gmail-draft.py ... --attach` to yourself |
| G6 | Draft IDs (`r-` plus digits) differ from message IDs; `drafts get` takes the draft ID | SKILL §4 | 2026-10-29 | observed | 2026-12-09 | probe: `gog gmail drafts list -j` |
| G7 | `gog gmail search` returns one row per thread; the shown message may not hold the attachments | gmail.md | 2026-10 | observed | 2026-10 | observe |
| G8 | `gog gmail search` defaults to `--max=10` | gmail.md | 2026-12-09 | help | 2026-12-09, v0.48.3 | help: `gog gmail search --help` has `--max=10` |
| G9 | Many back-to-back reads trigger `403 rateLimitExceeded` ("Units per minute per user"); about 20 seconds of backoff clears it | gmail.md | 2026-10 | observed | 2026-10-29 | observe |
| G10 | Attachment filenames can contain `:` | gmail.md | 2026-10 | observed | 2026-10 | observe |
| G11 | `gog gmail forward` carries attachments unless `--skip-attachments` | gmail.md | 2026-09-29 | observed | 2026-09-29 | probe: `gog gmail forward --help` |
| G12 | Label metadata counts messages; search counts threads | gmail.md | 2026 (undated) | observed | 2026 (undated) | observe |
| G13 | Daily send quota is about 100 recipients (consumer) and 1,500 (Workspace) | gmail.md | 2025-09-06 | docs | 2025-09-06 | docs: Google Workspace and Apps Script quota pages |
| G14 | Apps Script GmailApp can corrupt emoji; MailApp handles emoji in the body; subjects have no fix | gmail.md | 2025-09-06 | observed | 2025-09-06 | test: Apps Script draft with emoji |

## Gmail connector

| ID | Claim | Rule in | First seen | Evidence | Last checked | Recheck |
|---|---|---|---|---|---|---|
| M1 | The connector's `send_message`, `reply`, and `forward` send immediately; `reply` is not a draft | SKILL §2 | 2026-12-09 | schema | 2026-12-09 | schema: `reply`, `send_message`, `forward` |
| M2 | `create_draft` takes `htmlBody` plus `body` as the plain alternative | SKILL §4 | 2026-12-09 | schema | 2026-12-09 | schema: `create_draft` |
| M3 | `update_draft` with only `body` clears the existing HTML part | SKILL §4 | 2026-12-09 | schema | 2026-12-09 | schema: `update_draft` |
| M4 | Attachments through the connector are base64 in the call, which costs many tokens; gog attaches by path | gmail.md | 2026-09-29 | observed, schema | 2026-12-09 | schema: `create_draft` attachment fields |
| M6 | Codex has its own Gmail, Google Drive, and Google Calendar plugins (OpenAI app connectors), separate from the claude.ai connectors and signed into one account each; their tool schemas are not on disk, so their send tools are unverified | SKILL §1, §2 | 2026-12-09 (gmail 0.1.10, google-drive 0.1.28, google-calendar 1.2.7) | observed | 2026-12-09 | probe: in a Codex session, list the plugins' tools and read their descriptions |
| M7 | Anthropic's `google-workspace` skill (synced from claude.ai into Claude only) covers editing Docs, Sheets, and Slides through the claude.ai Docs, Sheets, and Slides connectors | SKILL §1, §6; docs.md; sheets.md | 2026-12-18 | docs | 2026-12-18 | probe: read the synced `google-workspace` SKILL.md under `~/.claude/skills/synced/` and check its description and connector table |
| M5 | Connectors can be signed out in unattended sessions; `/mcp` reconnects | SKILL §5 | 2026-09-29 | observed | 2026-10-10 | observe |

## Drive

| ID | Claim | Rule in | First seen | Evidence | Last checked | Recheck |
|---|---|---|---|---|---|---|
| D1 | `gog drive upload --replace <id>` replaces content and keeps the ID and link | drive.md | 2026-10-25 | help, observed | 2026-12-09, v0.48.3 | help: `gog drive upload --help` has `--replace` |
| D2 | Drive renders raw Markdown, so `.md` can be uploaded without converting to a Doc | drive.md | 2026-10-25 | observed | 2026-12-02 | observe |
| D3 | `gog drive upload --convert-to doc` converts Markdown to a Google Doc | drive.md | 2026-10-26 | help | 2026-12-09, v0.48.3 | help: `gog drive upload --help` has `--convert-to` |
| D4 | Service accounts have about 0 bytes of Drive quota and cannot create files in a user's Drive | drive.md | 2026-11-10 | observed | 2026-11-10 | docs: Drive API service account docs |
| D5 | The Drive connector's `search_files` rejects `in parents`; `read_file_content` refuses non-Google files | drive.md | 2026-11-05 | observed | 2026-11-22 | schema: `search_files`, `read_file_content` |
| D6 | `gog drive ls --parent <id>` lists a folder | drive.md | 2026-11-05 | help | 2026-12-09, v0.48.3 | help: `gog drive ls --help` has `--parent` |
| D7 | Trashing in non-interactive mode needs `--force` | drive.md | 2026-10-26 | observed | 2026-10-26 | observe |
| D8 | `gog drive permissions <id>` lists who can read a file | drive.md | 2026-10-27 | observed | 2026-12-09, v0.48.3 | probe: `gog drive permissions --help` |
| D9 | The Drive connector on a very large doc saves its result to a temp file | drive.md | 2026-06 | observed | 2026-10 | observe |

## Docs

| ID | Claim | Rule in | First seen | Evidence | Last checked | Recheck |
|---|---|---|---|---|---|---|
| C1 | `docs cat` and `docs export` without `--tab` read only the first tab | docs.md | 2026-07 | observed | 2026-12-09, v0.48.3 | help: `gog docs cat --help` has `--all-tabs` |
| C2 | Markdown export keeps tables and links; txt and `cat` drop URLs | docs.md | 2026-06-30 | observed | 2026-06-30 | test: export a doc with a link both ways |
| C3 | Whole-doc export of a large doc times out or fails with `403 exportSizeLimitExceeded` | docs.md | 2026-07 | observed | 2026-12-04 | observe |
| C4 | `docs raw` on big multi-tab docs sometimes fails with an http2 header timeout | docs.md | 2026-10-22 | observed | 2026-12-09 | observe |
| C5 | Date smart chips have no `textRun`; their text is in `dateElement.dateElementProperties.displayText` | docs.md | 2026-10-20 | observed | 2026-10-20 | probe: `gog docs raw` on a doc with a date chip |
| C6 | Inserted text inherits the style of the paragraph it lands in | docs.md | 2026-06-14 | observed | 2026-10-22 | test: `-n` is not enough; insert into a scratch doc |
| C7 | `find-replace` fails with a revision-ID mismatch while someone else edits | docs.md | 2026-10-28 | observed | 2026-10-28 | observe |
| C8 | `docs format --named-style` clears bold | docs.md | 2026-10-22 | observed | 2026-10-22 | test: scratch doc |
| C9 | Markdown `---` imports as literal dashes | docs.md | 2026-10-22 | observed | 2026-10-22 | test: scratch doc |
| C10 | Markdown conversion collapses fenced code blocks and can render bullets as `*` | docs.md | 2026-06-14 | observed | 2026-06-14 | test: scratch doc |
| C11 | `gog docs structure` lists paragraphs with their named style | docs.md | 2026-06-14 | observed | 2026-12-09, v0.48.3 | probe: `gog docs structure --help` |
| C12 | Raw `batchUpdate` on a multi-tab doc needs `tabId` in every location; failed batches roll back entirely | docs.md | 2026-09-17 | observed | 2026-09-17 | observe |
| C13 | `gog docs delete` takes `--start` and `--end` indices | docs.md | 2026-11-21 | help | 2026-12-09, v0.48.3 | help: `gog docs delete --help` has `--start` |
| C14 | Inserting at the very start needs the marker before the first paragraph, not after a previous one | docs.md | 2026-11-24 | observed | 2026-11-24 | observe |
| C15 | `find-replace --format markdown` exists for markdown replacements | docs.md | 2026-10-22 | help | 2026-12-09, v0.48.3 | help: `gog docs find-replace --help` has `--format` |
| C16 | `gog docs update --markdown` rebuilds tables with equal column widths (175 pt each), no header color, bold, or pinned header row | docs.md (Write) | 2026-12-14 | observed | 2026-12-14 | observe |

## Sheets

| ID | Claim | Rule in | First seen | Evidence | Last checked | Recheck |
|---|---|---|---|---|---|---|
| S1 | The Drive connector's `read_file_content` returns only a spreadsheet's first tab | sheets.md | 2026-06 | observed | 2026-06 | test: read a known multi-tab sheet |
| S2 | `gog sheets update` splits values on commas into rows and pipes into cells | sheets.md | 2026-06-14 | observed, help | 2026-12-09, v0.48.3 | help: `gog sheets update --help` has `comma-separated rows, pipe-separated cells` |
| S3 | `gog sheets update` defaults to `USER_ENTERED` input | sheets.md | 2026-05-11 | help | 2026-12-09, v0.48.3 | help: `gog sheets update --help` has `--input="USER_ENTERED"` |
| S4 | Row numbers from `--plain` drift when cells contain line breaks | sheets.md | 2026-11-08 | observed | 2026-11-08 | observe |
| S5 | An `.xlsx` in Drive fails through the Sheets API with `failedPrecondition` | sheets.md | 2026-07 | observed | 2026-07 | observe |
| S6 | `gog sheets metadata` and `gog sheets copy-paste` exist | sheets.md | 2026-06-14 | help | 2026-12-09, v0.48.3 | probe: `gog sheets metadata --help`, `gog sheets copy-paste --help` |
| S7 | Sheets trims trailing blank cells from returned rows | sheets.md | 2026-05-11 | observed | 2026-05-11 | observe |
| S8 | No API exports a single tab as XLSX | sheets.md | 2026-11-10 | docs | 2026-11-10 | docs: Drive export API |

## Calendar

| ID | Claim | Rule in | First seen | Evidence | Last checked | Recheck |
|---|---|---|---|---|---|---|
| K1 | `gog calendar events` defaults to `--max=10`, so multi-day queries silently stop early | calendar.md | 2026-11-20 | observed, help | 2026-12-09, v0.48.3 | help: `gog calendar events --help` has `--max=10` |
| K2 | `gog calendar raw` returns the full API event | calendar.md | 2026-11 | help | 2026-12-09, v0.48.3 | probe: `gog calendar raw --help` |
| K3 | `gog calendar update` takes `--send-updates` | calendar.md | 2026-11-22 | help | 2026-12-09, v0.48.3 | help: `gog calendar update --help` has `--send-updates` |
| K4 | An all-day event cannot be patched into a timed one (`400 invalid: Invalid start time`) | calendar.md | 2026-11-22 | observed | 2026-11-22 | observe |
| K5 | Calendar connector calls sometimes fail with `ECONNRESET`; one retry worked | calendar.md | 2026-10-13 | observed | 2026-10-13 | observe |
| K6 | Public calendars have a working iCal feed when the connector is down; private ones do not | calendar.md | 2026-10-10 | observed | 2026-10-10 | probe: `curl -sI` the public feed URL |

## Retired

Claims that stopped being true, kept so nobody relearns them. Move a row here with the date and what replaced it.

| ID | Claim | Retired | Replaced by |
|---|---|---|---|
| M0 | The Gmail connector can create drafts but cannot send (first seen 2026-09-29) | 2026-12-09 | M1: the connector now has `send_message`, `reply`, and `forward` |
