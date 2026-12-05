/*
 * app_logic.js — the web app's DOM-free logic, unit-tested under Node.
 *
 * Keeping these helpers free of `document` is what makes them testable without a
 * browser: move history (undo/redo), the unfolded-net layout for the colour editor,
 * the top-view picture of a last-layer case, and small facelet utilities.
 */
"use strict";

const FACE_ORDER = "URFDLB";

/** The move that undoes `token`: R -> R', R' -> R, R2 -> R2. */
function invertToken(token) {
  if (token.endsWith("'")) return token.slice(0, -1);
  if (token.endsWith("2")) return token;
  return token + "'";
}

/** Undo/redo history of moves, like a text editor's. */
class MoveHistory {
  constructor() { this.done = []; this.undone = []; }
  /** A new move clears the redo stack (as in every editor). */
  push(token) { this.done.push(token); this.undone = []; }
  /** Returns the move to *apply* in order to undo, or null. */
  undo() {
    if (!this.done.length) return null;
    const t = this.done.pop();
    this.undone.push(t);
    return invertToken(t);
  }
  /** Returns the move to apply in order to redo, or null. */
  redo() {
    if (!this.undone.length) return null;
    const t = this.undone.pop();
    this.done.push(t);
    return t;
  }
  clear() { this.done = []; this.undone = []; }
  get moves() { return [...this.done]; }
}

/**
 * Where each of the 54 stickers sits in the unfolded net (cell coordinates):
 *        U
 *      L F R B
 *        D
 */
function netLayout() {
  const origin = { U: [3, 0], L: [0, 3], F: [3, 3], R: [6, 3], B: [9, 3], D: [3, 6] };
  const cells = [];
  for (let f = 0; f < 6; f++) {
    const [ox, oy] = origin[FACE_ORDER[f]];
    for (let i = 0; i < 9; i++) cells.push({ index: 9 * f + i, x: ox + (i % 3), y: oy + Math.floor(i / 3), center: i === 4 });
  }
  return cells;
}

/** How many stickers of each colour (a valid cube has 9 of each). */
function colorCounts(facelets) {
  const counts = Object.fromEntries([...FACE_ORDER].map((c) => [c, 0]));
  for (const c of facelets) if (c in counts) counts[c]++;
  return counts;
}

/** The face (in the current orientation) whose centre shows colour letter `color`. */
function faceOfColor(facelets, color) {
  for (let f = 0; f < 6; f++) if (facelets[9 * f + 4] === color) return FACE_ORDER[f];
  return null;
}

/**
 * SVG of the last layer seen from above, with the top row of each side face around
 * it — the picture cubers use to recognise OLL/PLL cases.
 */
function topViewSVG(facelets, colors, size = 120) {
  const face = (name) => facelets.slice(9 * FACE_ORDER.indexOf(name), 9 * FACE_ORDER.indexOf(name) + 9);
  const [U, F, R, B, L] = ["U", "F", "R", "B", "L"].map(face);
  const c = size / 5.6, gap = c * 0.08, thin = c * 0.42, off = (size - 3 * c) / 2;
  const rects = [];
  const rect = (x, y, w, h, letter) =>
    rects.push(`<rect x="${(x + gap).toFixed(1)}" y="${(y + gap).toFixed(1)}" width="${(w - 2 * gap).toFixed(1)}" ` +
               `height="${(h - 2 * gap).toFixed(1)}" rx="${(c * 0.12).toFixed(1)}" fill="${colors[letter] || "#888"}" ` +
               `stroke="rgba(0,0,0,.28)" stroke-width="0.8"/>`);
  for (let i = 0; i < 9; i++) rect(off + (i % 3) * c, off + Math.floor(i / 3) * c, c, c, U[i]);
  for (let k = 0; k < 3; k++) {
    rect(off + k * c, off - thin - gap, c, thin, B[2 - k]);        // back row, seen from above
    rect(off + k * c, off + 3 * c + gap, c, thin, F[k]);           // front row
    rect(off - thin - gap, off + k * c, thin, c, L[k]);            // left column
    rect(off + 3 * c + gap, off + k * c, thin, c, R[2 - k]);       // right column
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}" ` +
         `role="img" aria-label="Hình nhìn từ trên">${rects.join("")}</svg>`;
}

if (typeof module !== "undefined") {
  module.exports = { invertToken, MoveHistory, netLayout, colorCounts, faceOfColor, topViewSVG };
}
