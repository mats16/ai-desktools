# Using the bundled kumu skills

Open `kumu-slides` for authoring, component examples, lint, local rendering, themes and Google publishing. Open `kumu-slides-composers` only to create or change a reusable composer. The workflow owns the order of work; kumu owns the JSON schema and drawing. Keep its commands and syntax in its skills, rather than copying them here.

## Setup and shared settings

The bundled skills require kumu 0.7.0. Their setup notice uses the pinned GitHub Release's native binary, installed on demand in a version-specific folder without replacing an existing version. Package registries may lag behind releases. Reuse a matching executable; otherwise follow that native installer. Apply the same executable path to every command below. Do not run `kumu skills` to install another copy of already bundled skills.

Use `desk.py` to find the workspace. kumu does not read `desk.toml`. Reuse known `[brand] copyright` and `company` values with `KUMU_COPYRIGHT` and `KUMU_COMPANY`, or put them in a company theme. Export `[google] quota_project` as `GOOGLE_CLOUD_QUOTA_PROJECT` when needed. Use a token or ADC as described by kumu. Unity Catalog connections are outside this slide migration.

Select a kumu theme per material and keep the same theme, composer, copyright, company and asset search settings for lint, render, plan and build. Prefer a `theme_file` beside deck.json. To share workspace themes or images by name, pass `--theme-dir <workspace>/themes/slides` and `--assets <workspace>/assets` on compiling commands. Company templates become themes through kumu's theme-from-deck guidance; no Google template deck is required.

## Checks and review artifacts

The deck reads the material's ledger: write `"references_file": "../references.json"` in `build/deck.json` and every independently linted deck manifest (including `build/pages_<owner>.json`), with the path relative to that manifest. List the facts each page states in its `factIds`, and write the visible source line as the page's `source` markup ("Ledger" in [materials.md](materials.md)). Then `kumu lint deck.json` also compares the pages' numbers with the facts and reports unverified facts and weak or stale sources on the pages that use them; add `--external` for customer-facing decks, so that a link to a source that is not public stops it. `kumu refs-dump deck.json` prints the facts, sources, and pages on one sheet for the source-check child. `kumu refs-search` finds sources and facts in earlier ledgers ("Ledger" in [materials.md](materials.md)).

[slides-flow-005] After an edit, run `kumu lint deck.json`; fix errors and judge warnings. Render the JSON locally with `kumu render deck.json --out <material folder>/build/render --changed`. Use a separate render folder for each deck. On the first review, inspect every current page, including `unchanged`; on later passes inspect changed images and any unresolved pages. Render full-size details to a separate folder when needed.

Before any `kumu new` or `kumu build`, including revisions after delivery, finish the ledger check (deck-flow-020 in [deliver.md](deliver.md)) on the final JSON and run full-deck lint; add `--external` for customer-facing decks. Resolve errors and any resulting page changes through local lint, render and review before publishing. Repeat this preflight after further edits.

For workflows that deliver a Google Slides URL, publish with `kumu new <folder> <YYYYMMDD_name> deck.json`, or run `kumu plan <URL> deck.json` and then `kumu build <URL> deck.json` with the same selection and settings. The material request and its agreed Drive destination authorize this publishing step. Read kumu's Google publishing guidance before writing. Fetch Google's pages with `kumu thumbnails <URL> --out <material folder>/build/google`; run `kumu lint deck.json --presentation <URL>` and use `kumu compare` for visual differences. Publish once, after `/deck-review` (step 10). Then inspect every Google page; a defect that only Google shows goes back through a JSON fix, lint, render, and one more build.

Review artifacts live in a per-material folder `$D` (for example `build/review`), separate from kumu's render and thumbnail folders. Make a contact sheet with `sheet.py` (`deck-review`). For review text, use `slides.py draft <material folder>/build/deck.json $D/deck.md` in this skill. It writes each page's text and speaker notes from the JSON without keys or component names, so reviewers read the words, not how the page was made. Refresh it after each round's fixes. For a deck made elsewhere, `slides.py text <URL> <file>` reads the saved text.

[slides-lint-035] Japanese wording remains part of review. kumu lint does not reproduce the old wording ledger, rewrite limits, or every yomiyasu rule. Run its text checks, review the Japanese against `deck-writing`, and compare before/after text for meaning risks (deck-review-018). Warnings retained with reasons and questions go in the review table; do not describe lint success as a complete Japanese-language assessment.

## Before delivery

Run full-deck lint with no page selection and report errors and retained warnings. After the last build and Google image check, run full-deck `kumu plan <URL> deck.json` with the same settings and no `--force`. Require empty `rebuild`, `frozen`, `theme`, `notes`, and `screen`, zero `remove` and `moves`, and no `composer` change. A missing or null field, a failed command, or an unreadable result is not success. Notes-only changes appear in `notes`. Resolve pending changes, fetch affected Google images again, and repeat the check after any further JSON, theme, composer or note edit. Report these results when delivering. `flow.py` shows commands to run; it does not execute them or certify completion.

## Existing decks and reuse

Do not send an old builder's deck to `kumu build --force` as a migration. Preserve the source and comments. Rewrite its content as kumu JSON and publish a separate deck when a migration is needed; ask before replacing an existing target. Existing Google decks can still be read, exported, copied and translated with this skill's `slides.py`. It has no dependency on the removed builder or linter. Old `wording.json` slide records and image-cache stamps are historical evidence only.

For kumu renderer or lint defects, use its reporting-issues guidance for `mats16/kumu`. For workflow, writing or review problems, use `desk-feedback` and `desk-kaizen` as before.
