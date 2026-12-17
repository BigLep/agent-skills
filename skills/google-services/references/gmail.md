# Gmail

Drafts and the no-send rule are in `SKILL.md`; this file covers reading, attachments, and inbox cleanup.

## Search and read

- `gog -a <account> gmail search '<query>' --max N -j --results-only` takes Gmail query syntax (`from:`, `subject:`, `newer_than:45d`, `before:YYYY/MM/DD`, `in:sent`). `--max` defaults to 10; pass `--all` (or a larger `--max`) when you need every match, and `--count` for the total.
- Search returns **one row per thread**, and the message ID shown may not be the one you want (for example, the one with the attachments). Read the whole thread with `gog gmail thread get <threadId> --full` before concluding something is missing.
- A connector `get_thread` on a long thread can exceed the tool-result limit; save the messages with gog (`gog gmail get <id> --format raw > f.eml`) and grep them.
- Unread counts differ between label metadata (counts messages) and search (counts threads). Say which one you report.
- Scope queries by sender or subject. A bare quoted phrase such as `"Closed #"` also matches body text and sweeps in unrelated mail.
- For inbox work add `in:inbox -in:spam -in:trash`.

## Attachments

- `gog gmail get <messageId> -j --results-only` lists `attachments[]` with `attachmentId` and `filename`; download each with `gog gmail attachment <messageId> <attachmentId> --out <path>`, or a whole thread's with `gog gmail thread get <threadId> --download --out-dir <dir>`.
- Filenames can contain `:` and spaces; quote every path.
- `pdftotext -layout` extracts receipts and invoices cleanly.
- Attach files by path with gog (`--attach <path>`, repeatable). Passing a file through a connector as base64 costs a large number of tokens.
- `gog gmail forward` carries every attachment unless you pass `--skip-attachments`. Count attachments before forwarding to a service that ingests them (a forward with both an invoice and a receipt PDF created two expenses for one charge).

## Archive and labels

- Archive, never delete. Every archive query excludes starred mail (`-is:starred`): a star is the user's explicit hold.
- Run the query read-only first and show the user a table (subject, sender, date, why it matches). Hold direct human mail, account, security, billing, and access-expiry notices, and anything ambiguous. Archive only the approved set.
- After archiving, rerun the query and recount the inbox to confirm only held items remain.

## Quotas and limits

- Many back-to-back `get` or `attachment` calls trigger `403 rateLimitExceeded` ("Units per minute per user"). It is a short throttle: pause 1 to 2 seconds between calls, and on the error wait about 20 seconds and retry.
- Daily send quota is about 100 recipients on a consumer account and about 1,500 on Workspace, the same for the Gmail API, MailApp, and GmailApp. For a larger mail merge, create drafts and let the user send them.
- In Apps Script, GmailApp can corrupt emoji in drafts and sent mail; MailApp handles emoji in the body. No path fixes emoji in the subject.
- A receiving service that matches on sender (expense systems, ticketing) needs mail from the account it knows. A vendor's own "email this receipt" button sends from the vendor's address.
