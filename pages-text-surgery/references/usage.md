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

## Batch CLI and Python interface

Use an ordered JSON array of edit objects. Every anchor must be unique in the body **at the point that edit runs**, after all earlier edits. The batch preflights the entire plan, then runs the single-edit tool per step; any failure aborts the batch without publishing an output or record. It compares the final body to a replay of the complete plan, checks other text storages and objects, and writes one audit record containing each step and hash. Records contain manuscript text; protect them.

```json
[
  {"operation":"replace","anchor":"old phrase","text":"new phrase"},
  {"operation":"insert","anchor":"unique context","text":"inserted text ","position":"before"},
  {"operation":"delete","anchor":"unwanted phrase"}
]
```

```sh
python3 scripts/pages_batch.py apply original.pages revised.pages --plan edits.json --record batch.json
python3 scripts/pages_batch.py verify original.pages revised.pages --record batch.json
```

For programmatic use, add the skill's `scripts` directory to `sys.path`, then:

```python
from pages_batch import apply_batch, verify
import json
result = apply_batch("original.pages", "revised.pages", [
    {"operation": "replace", "anchor": "old phrase", "text": "new phrase"}
], "batch.json")
with open("batch.json", encoding="utf-8") as f:
    verification = verify("original.pages", "revised.pages", json.load(f))
```

The API raises `pages_tool.Error` on a rejected edit and may raise I/O errors. It does not provide an HTTP server. `verify` independently replays the recorded text operations and compares archives, but does not independently prove the formatting shifts are semantically correct or that Apple Pages can render the output. Inspect the result in Pages; use LibreOffice as an additional check when available. Batch matching is limited to the body and inherits the single-edit tool's control-character and archive-format limitations.
