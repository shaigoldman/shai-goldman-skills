---
name: pages-text-surgery
description: Make guarded text replacements, insertions, and deletions in Apple Pages .pages files while preserving native structure, and compare the output with its original. Use when asked to directly edit or verify an Apple Pages document without converting it to Word.
---

# Pages text surgery

Use `scripts/pages_tool.py` for exact edits within the body text of an Apple Pages ZIP-format `.pages` file. Read [the usage guide](references/usage.md) for commands, prerequisites, verification limits, and examples.

1. Inspect the source and choose a unique exact anchor, including surrounding words as needed. Work on a new output file, never overwrite the original. Do not insert or delete paragraph breaks, object markers, or attachments with this tool.
2. Run `replace`, `insert`, or `delete` with an edit-record path. The tool checks for a unique match, adjusts text-position tables using a schema-aware editor, rejects warnings, rereads the result, and compares the complete body and all other text storages, archive entries, and document objects. Keep the record with the output.
3. Independently run `verify` with the source, output, and record. It confirms the recorded text difference and checks for unrelated object or file-content changes. It lists the text-storage fields that changed; formatting and anchor tables can legitimately change after a length-changing edit. It does not establish that the new formatting and anchors render correctly.
4. Open and inspect the copy in Apple Pages, especially the edit, adjacent formatting, comments, footnotes, and page flow, before treating it as production-ready. LibreOffice is a helpful independent import check, not proof of Apple Pages compatibility. Preview images are not regenerated.
5. Only commit the verified output as the user's intended file after checks appropriate to the document. For unsupported input, formatting or errors, stop rather than bypass a guard. Match on raw body text; this does not currently edit footnotes, headers or text boxes. If the source has tracked changes, resolve them or inspect with care: a match can occur in tracked-deleted text.

The scripts include a vendored MIT-licensed editor and codec; preserve its license. For multiple edits use `scripts/pages_batch.py`: it provides a JSON-plan CLI and Python `apply_batch`/`verify` functions, with per-edit checks and a cumulative replay. See the guide. Insertions/deletions and variable-length replacements are experimental until validated in native Pages. Never present the structural verification as proof of layout fidelity.
