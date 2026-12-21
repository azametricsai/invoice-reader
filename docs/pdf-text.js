/* Text of a PDF, one string per printed line, close to what pdfplumber gives the Python side. */

const SAME_LINE = 3; // points
const GAP = 1.5;

function toLines(items) {
  const rows = [];
  for (const it of items.sort((a, b) => a.y - b.y || a.x - b.x)) {
    const row = rows[rows.length - 1];
    if (row && it.y - row.y <= SAME_LINE) row.items.push(it);
    else rows.push({ y: it.y, items: [it] });
  }
  return rows.map(({ items: parts }) => {
    let line = "", end = null;
    for (const p of parts.sort((a, b) => a.x - b.x)) {
      if (end !== null && p.x - end > GAP) line += " ";
      line += p.str;
      end = p.x + p.width;
    }
    return line.replace(/\s+/g, " ").trim();
  });
}

export async function pdfText(pdfjs, data) {
  const task = pdfjs.getDocument({ data, isEvalSupported: false, verbosity: 0 });
  try {
    const doc = await task.promise;
    const out = [];
    for (let n = 1; n <= doc.numPages; n++) {
      const page = await doc.getPage(n);
      const view = page.getViewport({ scale: 1 }).transform; // also turns rotated pages upright
      const { items } = await page.getTextContent();
      out.push(...toLines(items.filter((i) => i.str && i.str.trim()).map((i) => {
        const [, , , , x, y] = pdfjs.Util.transform(view, i.transform);
        return { str: i.str, x, y, width: i.width };
      })));
    }
    return out.join("\n");
  } finally {
    await task.destroy();
  }
}
