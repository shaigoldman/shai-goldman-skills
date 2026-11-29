---
name: edit-torah-manuscripts
description: Edit and proofread Hebrew and Aramaic Torah manuscripts, shiur notes, and sefarim while preserving the author's learning and source quotations. Use for editorial review, correction lists, cumulative change logs, and preparing corrected Pages, Word, or PDF manuscripts.
---

# Edit Torah manuscripts

Treat the latest supplied manuscript as authoritative. Read [the editorial workflow](references/editorial.md) before planning or editing. Follow the user's current instructions about scope, permissions, output, and substantive changes; do not turn a previous project's numerical limits into global rules.

1. Identify the latest source file and readable reference copy, preserve the original, and inspect the context and intended audience. Record any mismatch between versions. Work through the authorized material to completion rather than reporting after arbitrary batches.
2. Preserve Hebrew/Aramaic lomdus, authorial voice, quotations, abbreviations, textual variants, and the distinction between the author's position and a cited view. Fix verifiable spelling, grammar and punctuation within the user's scope. Never silently change the legal argument, source attribution, or interpretation: record a specific proposal for approval when the user's instructions require it. Do not recast an attested term as an error.
3. Verify source-dependent corrections using `torah-mekorot`; use `annotate-torah-sources` for footnotes, indexes, and summary/full-notes crosswalks. Check the cited edition and surrounding passage, not a snippet. Track exact evidence, variants, unsuccessful searches and unresolved questions. Mark any emendation to a quotation and don't silently substitute another version.
4. Maintain one cumulative ledger with one record per occurrence and decision; do not present candidates as verified corrections. Run `scripts/review_ledger.py` to validate and summarize a UTF-8 CSV ledger. The script checks bookkeeping, not textual truth. Record before/after, category, printed page if verified, opening words of the entire paragraph, reason, and disposition. Follow any requested table format precisely.
5. Apply authorized edits to a safe copy using the relevant native workflow: `pages-text-surgery` for supported Pages text, documents skill for DOCX, and PDF skill for PDFs. For batches preserve edit records and independently compare the cumulative result. Do not claim visual fidelity based on extracted text alone; inspect rendered RTL pages, footnotes and pagination in the native application where possible, and report any unavailable check.
6. Deliver the corrected manuscript and a unified, grouped changelog or requested editorial report. Separate applied, preserved, unresolved and substantive proposals; give reliable location evidence and explicitly identify limitations. Preserve the Library identity of an existing working file when updating it.
