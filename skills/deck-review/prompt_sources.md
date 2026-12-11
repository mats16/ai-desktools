# Request to the child agent that checks facts against sources

The request you give the source-check child agent (deck-flow-019 in step 5 of `deck-workflow` → steps 1–5). It opens the sources of the facts in the material's `references.json` and checks the values against the source text, because the maker's `checked` is self-attested, and errors whose source was a chat, a meeting, or the maker's own reading passed every review so far (only a proofread that reopened the URLs caught them). Start it in the background and do not wait for it (deck-agents-013); it never blocks writing or building. `<findings file>` is `<material folder>/agents/sources_<pass>.md` (a child that takes over 「見ていない」: `sources_<pass>_<n>.md`). Pass it by path, not as text (deck-agents-014 in `deck-workflow` → child agents): the values every child shares go in `<material folder>/agents/brief.md`, and the child's own prompt names this file, `brief.md`, and what differs for that child. How to start it (a new child agent without the conversation) is in `deck-workflow` → child agents.

- **Pass 1 (facts):** after the facts are written into `references.json` in step 5. Delete the "Pages" section of the request.
- **Pass 2 (facts and pages):** after building the whole in step 8, together with round 1 of `/deck-review`. Keep the "Pages" section. For slides, pass the sheet of `kumu refs-dump <material folder>/build/deck.json > $D/facts.md` (`kumu-slides`; the facts, the sources, and each page's JSON with its notes, side by side); for documents, pass `$D/text.md` from `docs.py check <URL>` (`build-docs`). Facts set to `verified` in pass 1 are not checked again.
- For a content/structure fix after delivery that adds or changes facts, run pass 2 on the changed pages only (`kumu refs-dump … --pages <n,m>`).
- When a child returns items under 「見ていない」, start another child on them with the same request and the sentence in "Limit".

```text
You check the facts of a material against their sources. Open each source yourself and compare the value with the source text. Do not trust `status`: `checked` only means the maker says they looked. Do not edit the material, the outline, or references.json; write only the findings file (the parent sets `status` from your judgments).

## What to read
- Facts to check: <material folder>/references.json. Take the facts whose `status` is not `verified` and whose `category` is not `hypothesis`, in order of risk (`availability` → `computed` → `number` → `customer` → `name`). Each fact's `basis.refs` names its sources in `references` (`location`, `category`, `checkedAt`, `note`), and `basis.note` the place in them.
- `kumu lint <material folder>/references.json --brief` (`kumu-slides`): `ref/weak-source` marks the product facts whose only source is weak, and `ref/stale-source` the sources to reopen.
- Workspace rules: <the paths that `desk.py recipes <material folder>` (`deck-workflow`) lists: the recipes without `step`, the applicable `step: gather` recipes, those in the outline's 「使う決まり」, and the customer's memory.md> (open each whole; a rule about which sources may be used or cited takes priority over the plugin)
- Rules: "Sources" and deck-content-024, 025, 027, and 064 in content from the table in <deck-writing folder>/SKILL.md (what counts as a source, conflicting values, model generations, availability tables).

## How to open sources
- Public pages: fetch the page itself (the page-fetch tool you have, such as `WebFetch` or `fetch_content`, or `curl -sL`). A search result snippet is not the source. Read the tables and footnotes (legends such as ‡ in availability tables).
- GitHub: `gh api repos/<owner>/<repo>`, `gh api repos/<owner>/<repo>/contents/<path>`, or raw.githubusercontent.com (README, package.json, Cargo.toml, and so on).
- Google Slides and Docs: a file-storage tool in your tool list (such as a Google Drive MCP server), or `slides.py export <URL> /tmp/<name>.pptx` (`deck-workflow`) and the slide XML text; for Docs `docs.py export <URL> /tmp/<name>.pdf` (`build-docs`) and `pdftotext`. Do not run `kumu thumbnails` (it takes page images and shares the parent's rate limit).
- Meetings and chat: the tools in your tool list that hold meeting records and chat (such as Dahlia MCP, the 「Google Meet」 folder in Google Drive, Slack, Microsoft Teams). Read the part `basis.note` points to (time, message).
- Local data (category `data`): open the file and recompute. For `computed` facts, recompute from the original values in `basis.note`, not from rounded values (deck-content-037).

## How to judge each fact
- `合う`: the source says the same value or statement, within the same scope and conditions.
- `違う`: the source says something else. Quote the source's words and give the correct value.
- `言い過ぎ`: true only under a condition the fact dropped (region, plan, release stage, date, "up to"), or a generalization of one example.
- `確かめられない`: you could not open the source, or it does not mention the claim. Say which.
- For facts with `ref/weak-source` (a product fact whose only source is an article, a meeting, a chat, or something the user said): look for a primary source (the vendor's docs, the repository, the price list). If you find one, judge against it and give its URL. If there is none, judge `確かめられない` and say that only the weak source supports it.
- Judge product facts against the primary source (the project's own README and code, the vendor's docs) even when the fact cites a list or a summary (an awesome list, a search result, a blog). A list that names the project is not evidence of how it is built (in a trial, a fact checked only against an awesome list passed though the app's own README said otherwise).
- For values that change over time (stars, prices, model generations, release stages), judge against the source as of today and write today's date.

## Pages (pass 2 only)
- Slides: <facts.md path> (each page's JSON lists the facts it states in `factIds`; `speakerNotes` are the notes). Documents: <text.md path> (below `### Notes:` are the notes).
- Find statements on the pages that are not facts in the ledger (or not in the page's `factIds`) but need a source: availability and negations (「できない」「対応していない」「GA」「東京リージョンで使える」), limits and prices, the customer's environment and what the customer said, numbers, and the headings of pages that conclude (`言い切り`). Check them the same way and report them with the ID 「表にない」.
- Also report `hypothesis` facts whose page states them as an established fact (without 「見立て」「仮説」 or a similar marker).
- Do not check wording, layout, or the story. The review child agents cover those.

## Limit
Check up to 30 facts and statements, in the order above. In pass 2, spend at most 15 on facts, so that the page statements get checked too (facts were checked in pass 1; in a trial where a 30-row table took the whole limit, 9 of 11 errors on the pages went unchecked). List the rest under 「見ていない」 by ID (for statements, the page and the words), so that the parent can start another child on them. <If this child takes over an earlier child's 「見ていない」, write: 「Check only these: <the list>.」 Otherwise delete this sentence.>

## How to reply
One line per fact or statement: `<F-ID か 表にない> | <ページ（分かれば）> | <合う／違う／言い過ぎ／確かめられない> | <claim かページの言い方> | <出典の言い方（引用）> | <見た出典の URL と場所> | <直し方の案>`.
Then 「見ていない」: the IDs you did not reach (「なし」 if none).
Write all of the above to <findings file>, and in your reply write only the counts (per judgment) and that path.
```
