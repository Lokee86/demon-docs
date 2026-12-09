# Archivist: a check for Markdown memory

A tiny, synthetic decision log for showing Archivist to people whose agents already write memory to Markdown. It creates a new throwaway Git repo. It never reads or edits your actual vault.

## Run it

1. Get Archivist from the [v0.3.5 release](https://github.com/Lokee86/demon-docs/releases/tag/v0.3.5). Extract the archive and verify it against the release's `checksums.txt`.
2. With Python 3 and Git installed, run:

   ```text
   python archivist-memory-demo.py /path/to/ddocs
   ```

   On Windows, use the path to `ddocs.exe` instead. Verified on Linux x64 with the shipped 0.3.5 binary; the Windows run has not been tested. This bundle does not include any binary.

## What to show

- The check flags a stale folder index, a missing status, and a heading the schema recognizes as a misspelling.
- The fixes touch exactly two tracked files. The index adds the new note, the note gets the configured `status: unreviewed` default, and `Decison` becomes `Decision`. The decision text and the sample agent-owned `MEMORY.md` are unchanged.
- The read-only check passes after the fixes. See `verified-output.txt` for a real run.

For a real shared vault, start by running checks on a copy of just the folder you want Archivist to manage. Leave the agent's own memory index and raw sources out of that scope. Keep any fixes reviewable in Git rather than running unattended fixes against live memory.
