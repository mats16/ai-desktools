# Splitting fixes among page owners

[deck-review-011] Split verified 「直す」 findings only when at least four pages need substantial edits. Assign each JSON file to one owner, usually 2–4 pages each. Keep questions, claims, numbers, order and cross-page decisions with the parent. The parent does not edit assigned files until their owners return. Do not split documents. Older decks must be migrated deliberately before this JSON-only flow (`deck-workflow` → kumu integration).

[deck-review-015] Ask fresh children as `deck-workflow` describes under child agents. Pass this prompt by path, shared context in `agents/brief.md`, and the verified rows in `agents/fix_<round>_<owner>.md`. Use a different child from the reviewer.

```text
Fix only your assigned page JSON files and the verified rows below. Read the shared brief, outline, page images, workspace recipes and customer memory, deck-design, and kumu-slides for authoring and components. Follow the bundled-version setup notice. Use the parent's composer, theme, brand values and CLI prefix.

Files: <assigned page files>
Rows: <findings path; page | file | problem | parent-decided fix>
Shared brief and outline: <paths>
Workspace rules and corrections: <paths and ledger.py list --deck result>
Current images: <paths>
Compilation settings: <values>

Edit the JSON directly with existing tools; use code when it is more efficient. Do not shrink text to fit. Do not edit the outline, deck.json or another owner's files. Do not publish or build to Google. Run kumu lint deck.json --pages <your page numbers> with the parent's settings. Fix errors in your files. Return each row with its result and retained warnings; return questions or changes outside your assignment without deciding them.
```

When children return, classify their questions, run whole-deck lint, render the changed pages and open them. Do not build; the deck is published once at delivery. If a child fails to return or leaves invalid JSON, the parent completes those fixes. No Python page functions or merge step remain.
