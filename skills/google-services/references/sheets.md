# Sheets

For edits through the claude.ai Sheets connector, load the `google-workspace` skill too. This file covers gog, the Drive connector, and the Sheets API from scripts.

## Read

- The Drive connector's `read_file_content` returns only the **first tab**. For another tab use `gog -a <account> sheets get <spreadsheetId> '<Tab name>!A1:Z'`, or, for a link-shared sheet, `curl -sL "https://docs.google.com/spreadsheets/d/<id>/export?format=csv&gid=<gid>"`. The `gid` is in the tab's URL.
- `--render UNFORMATTED_VALUE` gives numbers you can compute with; `FORMATTED_VALUE` gives what the user sees.
- Sheets trims trailing blank cells, so rows come back with different lengths: pad them before indexing columns.
- Find rows by their label, not by a fixed row number, since users insert rows.

- Run `gog sheets metadata <id>` first to see the tab names and confirm it is a native Sheet. An `.xlsx` stored in Drive fails with `400 failedPrecondition ... must not be an Office file`: download it instead.
- Never take row numbers from `--plain` line numbers: a cell with a line break splits one row across several output lines. Read with `-j` and locate rows by a stable ID right before writing.

## Write

- **`gog sheets update <id> <range> <values>` splits values on commas into rows and on pipes into cells.** To fill a column (`B3:B6`) pass one argument, `'a,b,c,d'`. Separate arguments land in the first cell as one string while gog reports success. A formula with commas cannot go through `update`; use `gog sheets copy-paste` (adjusts relative references) or `gog sheets batch-update`. Verify every write with `gog sheets get <id> <range> -p`.
- Before writing or deleting rows, save a backup of the range and verify afterwards by comparing the IDs present.
- `gog sheets update` parses input like typing in the UI (`--input USER_ENTERED`, the default), so `1-2` can become a date and `007` a number. Use `--input RAW` for literal text and date serials (epoch 1899-12-30); use `USER_ENTERED` for formulas.
- To extend formula columns when appending rows, copy the formulas down from the row above (a `copyPaste` request with `PASTE_FORMULA`) rather than writing formulas by hand, so the sheet stays the source of truth for its formulas.
- To make a new tab from a template, duplicate the template tab, then insert or delete rows; refuse if the target tab already exists.
- Give every write script a `--dry-run` and confirm its counts match the real run.
- There is no API to export a single tab as XLSX: export the whole file through Drive and delete the other tabs locally.
- A service account sees a sheet only after the sheet is shared with the service account's email (Viewer to read or export, Editor to write).
