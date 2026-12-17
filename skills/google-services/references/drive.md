# Drive

## Read and download

- `gog -a <account> drive get <id> -j` gives metadata (`modifiedTime`, owners, MIME type); `gog drive download <id> --out <path>` downloads. For a Google Doc, add `--format md` (keeps tables and links); see `docs.md` for tabs and size limits.
- A file shared with only one account returns 404 to the others: retry with each account before calling it missing.
- Put downloads in a temp or scratch directory unless the user wants them kept in the repo.
- The Drive connector's `read_file_content` returns only the **first tab** of a multi-tab spreadsheet; see `sheets.md`.
- On a very large file the Drive connector saves its result to a temp file; parse that file with a script rather than reading it whole.
- Drive connector limits: `search_files` rejects `'<id>' in parents` (list a folder with `gog drive ls --parent <id>`); `read_file_content` refuses non-Google files (use `download_file_content`); `includeRichMetadata` on searches can exceed the result limit.
- Trashing or deleting needs `--force` in non-interactive mode; get the user's yes for each file first.

## Upload and replace

- New file: `gog drive upload <path> --name <name> --parent <folderId>`. Replace the content of an existing file, keeping its ID and link: `gog drive upload <path> --replace <fileId>`.
- Drive renders raw Markdown, so `.md` files can be pushed as-is with `--mime-type text/markdown`. Convert to a Google Doc (`--convert-to doc`) only when people will comment on or co-edit it; from then on the Google Doc is the source of truth and the local file is a frozen snapshot.
- Upload with a service account fails: it has about 0 bytes of Drive quota. Write to the user's Drive with the user's own OAuth.

## Sync with overwrite protection

A repo-to-Drive sync must not clobber edits someone made on Drive. The pattern that works:

1. Keep an index of local path, Drive file ID, and the `modifiedTime` recorded right after the last push.
2. Before replacing, compare Drive's current `modifiedTime` with the recorded one. If they differ, report a conflict and skip the file; the user merges (download, reconcile), then forces the push.
3. Keep an ignore list for paths that must never be pushed (private material, files whose Google Doc is now the source of truth).

## Sharing

- Before writing sensitive content into a file, check who can read it: `gog drive permissions <id>`. Treat "anyone with the link" as public.
- Sharing or changing permissions affects other people and needs the user's yes for each file.
- A Drive 403 from a script with its own Cloud project can mean the Drive or Sheets API is not enabled in that project.
