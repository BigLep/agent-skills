# Docs

For edits through the claude.ai Docs connector, load the `google-workspace` skill too. This file covers gog.

## Read

- **Tabs**: `gog docs cat <id>` and `gog docs export <id>` read only the default (first) tab. List tabs with `gog docs list-tabs <id> -p`, then pass `--tab <title or tab ID>`, or use `gog docs cat <id> --all-tabs`. A "tab not found" error usually means the user renamed or split the tab: ask, don't guess.
- **Format**: export as Markdown (`gog docs export <id> --format md --out f.md`). Plain text (`txt`, `cat`) drops link URLs and flattens tables. In the Markdown export, bullets inside a table cell come out as one space-separated run.
- **Size**: a whole-doc export of a large doc (several hundred KB) times out or fails with `403 exportSizeLimitExceeded`. Export one tab at a time, or read `gog docs cat <id> --all-tabs --max-bytes 0`, or walk the JSON from `gog docs raw <id> --tab <tab>`.
- `gog docs raw` on big multi-tab docs sometimes fails with "http2: timeout awaiting response headers"; retry it.
- In `docs raw` JSON, text lives in `textRun.content`, but date smart chips have no `textRun`: read `dateElement.dateElementProperties.displayText`, and rich links from `richLink.richLinkProperties.uri`. Heading level is `paragraphStyle.namedStyleType` (`HEADING_N`).

## Write

- **Inserted text inherits the style of the paragraph it lands in**: text inserted after a heading becomes a heading. To insert a Markdown block safely: (1) `gog docs insert <id> "\n<unique marker>" --index <end of anchor paragraph - 1>`, (2) `gog docs format <id> --match "<marker>" --named-style NORMAL_TEXT --no-bullets`, (3) `gog docs find-replace <id> "<marker>" --content-file block.md --format markdown --first`.
- To insert at the very start of a doc, insert `"<marker>\n"` at the first paragraph's start index (no previous paragraph exists to anchor on).
- `find-replace` fails with "required revision ID does not match the latest revision" while someone else is editing. Retrying the marker replace is safe because the marker is unique.
- After writing, re-read the doc: confirm no marker remains and your content (or an ID you embedded in it) is present.
- `gog docs format --named-style` clears bold; re-apply `--bold` afterwards.
- Markdown `---` imports as literal dashes; leave horizontal rules out.
- Pasted headings go one level below the heading they land under. Check that heading's level in each target doc, because sibling docs differ.
- For small in-place fixes, `gog docs find-replace "<old>" "<new>" --first --match-case` on text unique to your own content leaves the user's text untouched.
- To delete several ranges with `gog docs delete --start N --end M`, delete from the end of the doc backwards so earlier indices stay valid.
- Markdown conversion (`docs write --markdown`, `find-replace --format markdown`) collapses fenced code blocks into one paragraph and can render bullets as literal `*`. Keep code out of Docs; for a whole new document, `gog drive upload <file.md> --convert-to doc` converts more faithfully.
- Check styles after any write with `gog docs structure <id> --tab <tab>`, which lists each paragraph with its named style.
- **Replacing a styled table with Markdown loses its styling.** `gog docs update --markdown` builds tables with equal fixed column widths, no header color, no bold header, and no pinned header row. Prefer editing cell text in place. If a table must be rebuilt, first save the old table's styling from `gog docs raw` (column widths, header `backgroundColor`, header bold, `tableRowStyle.tableHeader`), then restore it in one raw `batchUpdate`: `updateTableColumnProperties` per column (`FIXED_WIDTH`), `updateTableCellStyle` on row 0, `updateTextStyle` bold on the header cells, and `pinTableHeaderRows`, with `tabId` in every location. Re-fetch and check before reporting done.
- Locate rows and sections by their content right before writing, not by a saved index: users reorder table rows.
- Send a raw `batchUpdate` with `gog -a <account> api call docs v1 docs.documents.batchUpdate --params='{"documentId":"<id>"}' --body=@requests.json --allow-write --force`.
- Raw `batchUpdate` on a multi-tab doc: put `"tabId": "t.X"` in every `location` and `range`, or indices resolve against the first tab and fail with a misleading "index must be less than end index" error. A failed batch rolls back entirely, so fix and resubmit. `deleteContentRange` cannot include a paragraph's final newline. Inside a table cell, insert at the cell's start index plus 1.
- Only insert around the user's own text (agendas, stray characters under a heading). Never rewrite or remove it.
- Make repeated pastes idempotent: embed a unique ID (such as a link) in each paste and search for it before pasting again.
- Run a dry run (`-n`) and check where the text will land before every real write.
