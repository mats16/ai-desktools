# Steps 10–11: delivering and cleaning up

Steps 10–11 of "Overall flow" in [SKILL.md](SKILL.md), for decks and documents, and what to keep afterwards.

## 10. Deliver

[deck-flow-020] **Before publishing slides (before the report for documents), check the ledger.** Run `kumu lint <material folder>/references.json --brief` (`kumu-slides`; for slides also full-deck `kumu lint build/deck.json` on the final JSON, with `--external` for customer-facing ones). Reopen the sources it lists as stale (`ref/stale-source`) and any whose page now shows a newer update date, fix what changed (facts and pages), and set `checkedAt` and `updatedAt`. Resolve the facts still `unverified`: open the source, or take the fact off the pages and ask. Also run it when a request after delivery changes the facts of a material checked more than 14 days ago. Stale sources caused wrong model generations, prices, and descriptions of our own tools in past corrections.

**Publish the deck once.** For slides, build the reviewed JSON now: `kumu new` to the agreed Drive destination, or `kumu plan` and `kumu build` for an existing URL (kumu integration in [kumu.md](kumu.md)). Fetch Google's images, run `kumu lint deck.json --presentation <URL>`, open every page, and run the saved-deck checks there. Write the URL as deck-drive-003 in [drive.md](drive.md) says.

[deck-flow-022] **When the request also asks for speaker notes or a video, go on to them right after the deck is finished, without stopping.** Run in this order: finish the deck (9 and deck-flow-020, which can still change pages) → write the notes for the whole deck (`build-vids` → voiceover scripts) → make the video (`build-vids`), only if a video was asked for → deliver everything in one report. Keep the order, because the notes are written from the finished pages and the video reads the notes. A request for a video alone also runs the notes first. Do not report or wait for the user between the steps. If a step would ask the user (such as moving content from the notes to the pages in step 2 of build-vids), skip that part and put the question in the final report. Do not ask about the video: it uses a Conversational voice unless the request names a voice or avatar scenes (step 1 of build-vids).

Put the final report in one message. Include:

- The Drive URLs (the material and anything else you made)
- The `/deck-review` findings table and the count per round (step 7 of `deck-review`)
- The list of questions for the user: the items set to 「聞く」 along the way (plan-review findings that change the audience, the question, or the claim; proposals that change claims, numbers, or order; proposals to add, delete, or split pages; things the rules do not decide; what child agents returned). Pages split because they did not fit are also asked about here (deck-flow-010)
- The key points of the three-representative-pages log (up to 3 lines; slides-flow-009)
- Which correction was routed to which rule (`desk-feedback` → recording a correction)
- What the source check changed, and the rows still 「照合中」 or `確かめられない` (deck-flow-019)
- If notes or a video were asked for: what step 7 of `build-vids` → voiceover scripts lists, and the Vids URL (deck-flow-022)

If `[feedback.google_comments] watch_hours` in `desk.toml` is greater than 0, start watching comments after delivery (deck-comments-004 in `comments.md`). If it is 0 or unset, do not watch.

## 11. Clean up

Check that no findings for this material remain with the destination 「未」 (`ledger.py list --deck <material folder> --open`; so that if a correction drops out of a conversation summary, it can be picked up again from the ledger), and that 「あと」 in the three-representative-pages log is filled in (`desk-feedback` → routing). Check that every material you used is a source in the material's `references.json`, because later materials find it there with `grep`. Do not leave PDFs or images used for checking in the folder ("What to keep" below).

## What to keep

- Keep the deliverables (Google Slides and Google Docs on Drive, html and csv, pptx from before 2026-10-07, docx from before 2026-10-09, PDFs made from HTML and handed over) and the documents (`構成案*.md`, `社内メモ_*.md`, `progress.jsonl`, `references.json`, research notes).
- Delete the children's working folder (`agents/`; deck-agents-014), generator scripts, images and PDFs used for checking, `__pycache__`, `.venv`, and old versions of the outline once the material is no longer in use.
- Keep `build/` only for materials likely to be edited again. List the current `build/` folders with `find Customers Internal -maxdepth 3 -type d -name build`. Do not decide to delete one just because it exists; check each material's work status and whether it will be edited. Google Slides materials cannot be rebuilt without `build/deck.json` and the page JSON (older materials: `build/pages.py`), and Google Docs materials without `build/doc.md`, so do not delete them until there is no prospect of editing. Materials whose `build/` was deleted, and documents that started being edited in the UI, are edited in the UI and not rebuilt from then on. Edit docx and pptx from before 2026-10-07 by the official skill's editing procedure (unzip → rewrite the XML → zip).
