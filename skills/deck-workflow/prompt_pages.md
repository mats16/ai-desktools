# Request to child agents that write pages

Use this for the split in slides-flow-016. Pass the prompt by path (deck-agents-014 in `agents.md`), with shared context in `<material folder>/agents/brief.md`. Start fresh children as `agents.md` describes. Write decisions into the outline before assigning pages.

```text
Write only your assigned pages as slides/v1 JSON, one file per page. Read the shared brief, the whole outline, the assigned source rows, the representative pages, and each workspace recipe named in the brief. Read the skills deck-writing and deck-design for content and visual principles, then kumu-slides for authoring and components. Follow its bundled-version setup notice. Use kumu schema --brief with the same composer as the parent. Do not create a composer or guess component keys.

Your pages: <outline numbers>
Your files: <material folder>/build/p<number>.json
Your manifest: <material folder>/build/pages_<owner>.json
Shared brief: <path>
Outline: <path>
Examples: <representative JSON files>
Workspace rules and customer memory: <paths from desk.py recipes>
Compilation settings and CLI prefix: <same as parent>

Copy only the frame from the examples, choosing each page's form from its message. Follow the outline's 「書き方の取り決め」 and source table. Write a source line for claims and numbers. Prefer direct JSON and existing tools; use code when it is more efficient. Do not change claims, numbers, page order, the outline, deck.json, or other owners' files. Return unresolved questions rather than inventing facts.

List your page files in outline order in a slides/v1 kind: deck manifest. Set its references_file to ../references.json (relative to the manifest in build/), so its pages' factIds resolve when linted independently. Run kumu lint pages_<owner>.json with the supplied settings. Fix errors and explain retained warnings. The parent publishes, so do not run new or build or write to Google. Return the manifest path, page count, lint result, changed page forms with reasons, and 「親に返すこと」 (page, question, proposed action; 「なし」 if none).
```
