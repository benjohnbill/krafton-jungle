# LLM daily pages

One page for each study Day of `LLM-from-scratch`. The agent writes it at close
(`jungle-close` step 7b) and publishes it on Pages. Plan:
`week14-15/AGENTS.md`, "LLM plan". Shape and build rules: user decided
2026-12-02.

## Files

- `YYYY-MM-DD.html`: the page, the original that Pages copies. A second Day on
  the same date gets `YYYY-MM-DD-dayN.html`. Below, `PAGE` is the file name
  without `.html`.
- `build/render.py`: builds `PAGE.html` from its template and his Logseq notes.
- `build/pages/PAGE.html`: the template, with one `/*STYLE*/` and one
  `<!--SUMMARY-->`.
- `build/fixes/PAGE.json`: spelling fixes, corrections, evidence links, image
  alt text, block selection.
- `build/snapshots/PAGE.json`: the selected Logseq blocks, written by `--fetch`.
- `build/style.css`, `build/assets/`: shared by every page.

## Page shape

- One file: figures are embedded. No Claude trace and no form of address.
- Under the h1, only the date. Then four sections in this order: `1. Table`
  (the flow, with today's part marked), `2. Summary`, `3. Evidence`,
  `4. Questions` (h3 `Solved Problems` and `Questions to Day N+1`). Section and
  h3 names are English. Do not add agent lead lines, color legends, or pass
  lines.
- `2. Summary` is his Logseq summary. It starts at the h1 block `Day N - …` of
  that date's journal page (graph `main-trial`) and ends before the next h1.
  It keeps his tree, his heading levels (one level lower), and his numbered
  blocks. His own `~~strike~~` stays gray. Never edit his Logseq blocks.
- If the learner names a separate Logseq page for the summary, set `source_page`
  to that page title and use its entire block tree instead.
- If the journal has no `Day N` block, publish without section 2 and say so in
  the close report: a close does not always follow his notes.
- `3. Evidence` keeps only what his summary does not hold.
  - Transcription day: hand trace, measurements with his prediction quoted
    above them, `selfcheck` answers in a fold.
  - Experiment day: problem figure, changed value, prediction, result figure,
    next improvement.
- Terms are spelled as the site `GLOSSARY.md` spells them. A new term goes into
  that file before the page uses it.

## Build and publish a page

1. Template: copy the newest `build/pages/*.html` to `build/pages/PAGE.html`,
   then edit sections 1, 3, and 4.
2. Write `build/fixes/PAGE.json`. Keys, each optional:
   - `source_page`: an explicit Logseq page title. Uses all top-level blocks and
     their children. Use `select` only with the default journal source.
   - `spell`: `{"wrong": "right"}`. Applied to every block, with no mark.
   - `fix`: `{"<block id>": [["old", "new"]]}`. Shows `old` with a red strike
     and `new` in green.
   - `evidence`: `{"<block id>": "#anchor"}`. Adds an `Evidence →` link.
   - `alt`: `{"<block id>": "text"}`. Each image block needs one.
   - `select`: absent → the first `Day N` h1. `{"day": N}` → that Day's h1
     (a second Day on one date). `{"children_of": [ids]}` → the children of
     those blocks.
   - `math`: `["<block id>"]`. Renders the block as one display formula. A block
     tagged `#Math` needs no entry; `$…$` inside a line renders inline.
   - `agent_strike`: `true` when the agent wrote corrections into his blocks
     with `~~old~~ ==new==` (only on his request). Shows them as `fix` does.
     Without it, `~~strike~~` stays his own gray strike.
   - `heading`, `out`: for a note that is not a Day. `heading` names the
     section of his blocks (default `2. Summary`); `out` is the output path,
     relative to `llm-daily/` (`../transformer-explainer.html`).
   The render stops when a `fix` no longer matches, or when an entry names a
   block that is not on the page.
3. Run `python3 notes/pages/llm-daily/build/render.py PAGE --fetch` from
   `week14-15/`. Without `--fetch`, it renders from the snapshot.
   Code blocks use `benjohnbill.github.io/tools/code_window.py` at build time.
   The HTML includes the highlighted text. The shared `site.css` supplies the
   official Ayu Light colors, and the shared `code-window.css` supplies the code
   window style. The page needs no client-side library.
4. Check `PAGE.html`: the site `DESIGN.md` section 7 (headless render at 1000 px
   and 390 px, then `page-check`), and `benjohnbill.github.io/tools/check-text.py`.
5. Publish per memory `notes-always-deploy`:
   - Commit `PAGE.html`, `build/pages/PAGE.html`, `build/fixes/PAGE.json`, and
     `build/snapshots/PAGE.json` in the root repository. `render.py` writes
     `PAGE.html` and the snapshot, so the eval `commit` draft lists them as
     unrecorded: select them by path.
   - Copy `PAGE.html` byte for byte to
     `benjohnbill.github.io/study/week14-15/llm-daily/`. Add its card to the
     "LLM" hub in the week14-15 group, phase `Daily` (site `AGENTS.md`,
     "Cards" and "Project hubs").
   - Commit and push Pages, then move the pointer in the root repository and
     push. Confirm that the live URL serves the new page.
