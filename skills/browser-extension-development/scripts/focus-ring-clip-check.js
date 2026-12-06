(async (RING = 3) => {
  const out = [];
  const fields = document.querySelectorAll(
    "input:not([type=hidden]), textarea, select, button[role=combobox], .ui-select-trigger",
  );
  for (const el of fields) {
    if (!el.getClientRects().length) continue;
    el.focus();
    await new Promise((r) => setTimeout(r, 250));
    const r = el.getBoundingClientRect();
    for (let p = el.parentElement; p; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (s.overflowX === "visible" && s.overflowY === "visible") continue;
      const pr = p.getBoundingClientRect();
      const cut = {
        left: pr.left > r.left - RING + 0.5,
        right: pr.right < r.right + RING - 0.5,
        top: pr.top > r.top - RING + 0.5,
        bottom: pr.bottom < r.bottom + RING - 0.5,
      };
      const sides = Object.keys(cut).filter((k) => cut[k]);
      if (sides.length) {
        out.push({
          field: el.placeholder || el.getAttribute("aria-label") || el.type || el.tagName,
          clipper: String(p.className),
          sides: sides.join(","),
        });
        break;
      }
    }
  }
  return out;
})();
