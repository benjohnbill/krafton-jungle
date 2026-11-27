// Slack canvas helpers for team_notice.py. Runs in an Aside REPL session.
// Facts behind each step (tested 2026-11-27 on a self-DM canvas):
// - Only a real OS clipboard paste (Ctrl+V) converts Markdown and offers the
//   "Paste as" menu; synthetic paste events and navigator.clipboard time out.
// - A YouTube URL pasted on an empty line opens "Paste as" with "Card view".
// - Canvas blocks are `article[contenteditable] > .section`; headings carry
//   aria-level, cards contain `.card-view`, a folded heading gets
//   `collapse-closed`.
globalThis.TN = {
  SECTION: 'article[contenteditable="true"] > .section',

  async waitFor(fn, ms = 15000, step = 300) {
    for (let t = 0; t < ms; t += step) {
      const v = await fn();
      if (v) return v;
      await sleep(step);
    }
    return null;
  },

  sections() {
    return page.evaluate((sel) => [...document.querySelectorAll(sel)].map((e, i) => ({
      i,
      level: e.getAttribute('aria-level') || '',
      // A card section keeps `embedded-ui-section` even while off screen;
      // `.card-view` is rendered only when the card is near the viewport.
      card: e.classList.contains('embedded-ui-section'),
      url: (e.querySelector('.a11y-navigable-object-activator')?.textContent || '').trim(),
      cols: e.querySelector('table tr')?.cells.length || 0,
      folded: e.classList.contains('collapse-closed'),
      text: e.innerText.replace(/\s+/g, ' ').trim().slice(0, 120),
    })), TN.SECTION);
  },

  async open(team, channel) {
    if (!page || !page.url().includes(channel)) {
      await openTab(`https://app.slack.com/client/${team}/${channel}`);
    }
    const tab = await TN.waitFor(() => page.evaluate(() => !!document.querySelector('[data-qa="canvas"], [data-qa="channel_canvas"]')));
    if (!tab) throw new Error('channel header has no canvas control');
    return page.evaluate(() => (document.querySelector('[data-qa="canvas"]') ? 'exists' : 'none'));
  },

  async showCanvas() {
    if (await page.locator(TN.SECTION).count()) return;
    await page.evaluate(() => document.querySelector('[data-qa="canvas"]').click());
    if (!(await TN.waitFor(() => page.locator(TN.SECTION).count()))) throw new Error('canvas did not open');
  },

  async createBlank() {
    await page.evaluate(() => document.querySelector('[data-qa="channel_canvas"]').click());
    const item = await TN.waitFor(async () => (await page.locator('[role="menuitem"]', { hasText: 'New blank canvas' }).count()) > 0);
    if (!item) throw new Error('no "New blank canvas" item');
    await page.locator('[role="menuitem"]', { hasText: 'New blank canvas' }).first().click();
    if (!(await TN.waitFor(() => page.locator(TN.SECTION).count()))) throw new Error('blank canvas did not open');
  },

  async point(index, where) {
    const f = () => page.evaluate(({ sel, index, where }) => {
      const s = document.querySelectorAll(sel)[index];
      s.scrollIntoView({ block: 'center' });
      const r = s.getBoundingClientRect();
      return { x: where === 'start' ? r.x + 3 : r.x + r.width - 3, y: r.y + Math.min(r.height / 2, 12) };
    }, { sel: TN.SECTION, index, where });
    await f();
    await sleep(300);
    return f();
  },

  // Put the caret at the start or end of section `index` through the DOM
  // selection. Mouse clicks miss while cards above are still loading.
  async caret(index, where) {
    await page.evaluate(({ sel, index, where }) => {
      document.querySelector('article[contenteditable="true"]').focus();
      const s = document.querySelectorAll(sel)[index];
      s.scrollIntoView({ block: 'center' });
      const c = s.querySelector('.content') || s;
      const r = document.createRange();
      r.selectNodeContents(c);
      r.collapse(where === 'start');
      const g = getSelection();
      g.removeAllRanges();
      g.addRange(r);
    }, { sel: TN.SECTION, index, where });
  },

  // New empty line directly above section `index`.
  async lineAbove(index) {
    await TN.caret(index, 'start');
    await page.keyboard.press('Enter');
    await page.keyboard.press('ArrowUp');
  },

  // Select the paragraph whose text is `marker` and delete its text,
  // leaving the caret on the now empty line.
  async clearMarker(marker) {
    const idx = (await TN.sections()).findIndex((s) => s.text === marker);
    if (idx < 0) throw new Error(`marker ${marker} not found`);
    const picked = await page.evaluate(({ sel, idx }) => {
      document.querySelector('article[contenteditable="true"]').focus();
      const s = document.querySelectorAll(sel)[idx];
      s.scrollIntoView({ block: 'center' });
      const r = document.createRange();
      r.selectNodeContents(s.querySelector('.content') || s);
      const g = getSelection();
      g.removeAllRanges();
      g.addRange(r);
      return g.toString();
    }, { sel: TN.SECTION, idx });
    if (picked.trim() !== marker) throw new Error(`selection is "${picked}", not ${marker}`);
    await page.keyboard.press('Backspace');
    const gone = await TN.waitFor(async () => !(await TN.sections()).some((s) => s.text === marker), 3000);
    if (!gone) throw new Error(`marker ${marker} was not deleted`);
  },

  async typeTitle(title) {
    const p = await TN.point(0, 'start');
    await page.mouse.click(p.x, p.y);
    await page.keyboard.type(title);
    await page.keyboard.press('Enter');
  },

  async paste() {
    await page.keyboard.press('Control+V');
    await sleep(2500);
  },

  // Turn the paragraph `marker` into a card for `url`. The URL must already
  // be on the OS clipboard.
  async cardAt(marker, url) {
    const cards = async () => (await TN.sections()).filter((s) => s.card && s.url === url).length;
    const before = await cards();
    await TN.clearMarker(marker);
    await page.keyboard.press('Control+V');
    const menu = await TN.waitFor(async () => (await page.locator('[role="menuitem"][aria-label="Card view"]').count()) > 0, 8000);
    if (!menu) throw new Error(`no "Card view" menu at ${marker}`);
    await page.locator('[role="menuitem"][aria-label="Card view"]').first().click();
    const ok = await TN.waitFor(async () => (await cards()) > before, 10000);
    if (!ok) throw new Error(`card for ${url} did not appear at ${marker}`);
  },

  // Open the hover menu of section `index` (`Heading 2 Section Menu`,
  // `Table Section Menu`, ...) and click `item`.
  async sectionMenu(index, label, item) {
    const p = await TN.point(index, 'start');
    await page.mouse.move(p.x + 30, p.y + 6);
    await sleep(600);
    const b = await page.evaluate(({ label, y }) => {
      const bs = [...document.querySelectorAll(`[aria-label="${label}"]`)].filter((x) => x.getBoundingClientRect().width > 0);
      bs.sort((a, c) => Math.abs(a.getBoundingClientRect().y - y) - Math.abs(c.getBoundingClientRect().y - y));
      const r = bs[0]?.getBoundingClientRect();
      return r ? { x: r.x + r.width / 2, y: r.y + r.height / 2 } : null;
    }, { label, y: p.y });
    if (!b) throw new Error(`no "${label}" button at section ${index}`);
    await page.mouse.click(b.x, b.y);
    const it = page.locator('[role="menuitem"]', { hasText: item });
    if (!(await TN.waitFor(async () => (await it.count()) > 0, 4000))) throw new Error(`no "${item}" in ${label}`);
    await it.first().click();
  },

  async removeTable(index) {
    const n0 = (await TN.sections()).filter((s) => s.cols).length;
    await TN.sectionMenu(index, 'Table Section Menu', 'Remove section');
    const ok = await TN.waitFor(async () => (await TN.sections()).filter((s) => s.cols).length < n0, 4000);
    if (!ok) throw new Error(`table at section ${index} was not removed`);
  },

  // New empty paragraph after the last section. The canvas ends with a
  // quote line; the first Enter stays in the quote, the second leaves it.
  async lineAtEnd() {
    const n = (await TN.sections()).length;
    await TN.caret(n - 1, 'end');
    await page.keyboard.press('Enter');
    await page.keyboard.press('Enter');
    await page.keyboard.type('ENDSLOT');
    await TN.clearMarker('ENDSLOT');
  },

  async fold(headingText) {
    const idx = (await TN.sections()).findIndex((s) => s.level === '2' && s.text === headingText);
    if (idx < 0) throw new Error(`heading ${headingText} not found`);
    await TN.sectionMenu(idx, 'Heading 2 Section Menu', 'Collapse heading');
    const ok = await TN.waitFor(async () => (await TN.sections()).some((s) => s.text === headingText && s.folded), 4000);
    if (!ok) throw new Error('heading did not fold');
  },
};
console.log('TN ready');
