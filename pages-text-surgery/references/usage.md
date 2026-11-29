# Pages editing and verification

## Requirements and scope

Python 3.12 or newer; no extra dependencies. The source must be a local ZIP-format `.pages` file and the text must occur exactly once in the **raw body text**. Use `python3 scripts/vendor/pages_edit.py find 'phrase' file.pages --where body --raw` to find matches, but note that the wrapper enforces uniqueness in the raw body, including tracked changes. Anchor with surrounding text if necessary. A UTF-16 position is used internally, including for emoji.

The tool only modifies a copy. It supports one edit per call; for multiple edits apply sequentially and preserve each record. It refuses an existing output or record, an ambiguous/missing anchor, unsupported control/paragraph/attachment characters, an editor warning, or failure in structural comparison. Avoid edits across runs whose desired formatting is unclear and inspect formatting and anchors after editing.

## Commands

Run from the skill directory:

```sh
# Replace a unique phrase, including with a different-length phrase.
python3 scripts/pages_tool.py replace original.pages changed.pages \
  --anchor 'יום ראושן' --text 'יום ראשון' --record change.json

# Insert before or after a unique phrase.
python3 scripts/pages_tool.py insert original.pages changed.pages \
  --anchor 'unique phrase' --text 'added text ' --position before --record change.json

# Delete a unique phrase.
python3 scripts/pages_tool.py delete original.pages changed.pages \
  --anchor 'unique phrase' --record change.json

# Repeat the check independently; the exact original, output and record are required.
python3 scripts/pages_tool.py verify original.pages changed.pages --record change.json
```

Quote strings carefully in your shell. A record contains the full anchor and new text as well as SHA-256 hashes; keep it private when the text is private. Use new paths for each invocation. `verify` fails if source or result differs from the hashes or the recorded edit doesn't explain the whole body text change. It additionally compares every other readable text storage, the content of all non-document ZIP entries, object identities and metadata (excluding encoded message lengths), and all other document object payloads. It reports modified fields within the body storage; these can include formatting, attachment, comment, and other position tables. ZIP metadata, compression bytes, and layout are not compared. This is not a semantic proof that every formatting or anchor adjustment is correct, or that Pages can open the output. The embedded preview stays stale until saved by Pages. Always inspect in Pages.

## Provenance

The editor and codec in `scripts/vendor/` are from [LennartHennigs/pages2md](https://github.com/LennartHennigs/pages2md), MIT licensed; the included `LICENSE` preserves its copyright and conditions. The wrapper uses its structured text/storage and table-shifting functions and imposes additional fail-closed, copy-only checks. The vendor project describes its own writing support as experimental; independent native Pages validation is essential.
