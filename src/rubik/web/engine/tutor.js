/*
 * tutor.js — the hint engine (port of rubik/tutor.py): "what should I do next?"
 *
 * Two kinds of help: the machine's answer (the shortest solution we can afford to
 * find, proven optimal when the cube is close to solved) and the teacher's answer
 * (the CFOP stage and the next step of the method).
 */
import { FACE_TURNS } from "./cube.js";
import { asCubie, CubieCube } from "./cubie.js";
import { crossSolved, f2lSolved, ollSolved, ROTATION_TO_BOTTOM, slotSolved, SLOTS, solveCfop, solvedUpToAuf } from "./cfop.js";
import { optimalSolve, solve } from "./twophase.js";

/*
 * Same strategy as Python, different budget: JavaScript runs these searches ~30x
 * faster, so the browser affords deeper *proofs* of optimality. Measured on a far
 * cube (where the search must exhaust the whole tree): depth 10 ≈ 0.03 s,
 * 11 ≈ 0.3 s, 12 ≈ 4 s. Python uses 8 and 10.
 */
/** An optimal search this deep is always cheap, even on a far-away cube. */
export const CHEAP_DEPTH = 11;
/** If two-phase finds at most this many moves, prove the optimum (it is then close). */
export const OPTIMAL_LIMIT = 12;
/** Depth limit for "every optimal first move" (18 searches one level shallower). */
export const BEST_FIRST_DEPTH = 9;

/** {moves, optimal}: optimal IDA* if cheap, else two-phase (then optimal if short). */
export function shortestSolution(cube, optimalLimit = OPTIMAL_LIMIT, timeout = 3.0) {
  const c = asCubie(cube);
  let best = optimalSolve(c, CHEAP_DEPTH);
  if (best !== null) return { moves: best, optimal: true };
  const upper = solve(c, { timeout }).moves;
  if (upper.length <= optimalLimit) {
    best = optimalSolve(c, upper.length);
    return { moves: best !== null ? best : upper, optimal: true };
  }
  return { moves: upper, optimal: false };
}

/** [distance, moves]: every move that starts some optimal solution ([-1, []] if too far). */
export function bestFirstMoves(cube, maxDepth = 8) {
  const c = asCubie(cube);
  if (c.isSolved()) return [0, []];
  const best = optimalSolve(c, maxDepth);
  if (best === null) return [-1, []];
  const d = best.length;
  const good = FACE_TURNS.filter((move) => {
    const rest = optimalSolve(c.multiply(CubieCube.move(move)), d - 1);
    return rest !== null && rest.length === d - 1;
  });
  return [d, good];
}

/** Name of the CFOP stage the cube is in (cross on D). */
export function cfopStage(cube) {
  const c = asCubie(cube);
  if (c.isSolved()) return "Solved";
  if (!crossSolved(c)) return "Cross";
  if (!f2lSolved(c)) return `F2L (${Object.keys(SLOTS).filter((s) => slotSolved(c, s)).length}/4)`;
  if (!ollSolved(c)) return "OLL";
  if (!solvedUpToAuf(c)) return "PLL";
  return "AUF";
}

/** Plain-text hint, as printed by `rubik hint`. */
function hintText(h) {
  if (h.stage === "Solved") return "Khối Rubik đã được giải xong!";
  const kind = h.shortest.optimal ? "tối ưu (đã chứng minh ngắn nhất)" : "gần tối ưu (thuật toán hai pha)";
  const lines = [`Giai đoạn hiện tại: ${h.stage}`];
  if (h.cfop && h.cfop.steps[0].stage === "Rotation") lines.push(`Trước tiên: ${h.cfop.steps[0].explanation}`);
  const show = (s) => lines.push(`Bước CFOP tiếp theo — ${s.title}: ${s.moves.join(" ")}`, `  ${s.explanation}`);
  if (h.nextStep !== null && h.nextStep.stage !== "Rotation") show(h.nextStep);
  else if (h.nextStep !== null) {
    const following = h.cfop.steps.slice(1).find((s) => s.moves.length);
    if (following) show(following);
  }
  lines.push(`Lời giải ngắn nhất tìm được (${h.shortest.moves.length} nước, ${kind}; giữ nguyên hướng cầm hiện tại):`);
  lines.push("  " + h.shortest.moves.join(" "));
  return lines.join("\n");
}

/** Both kinds of help for a facelet Cube; `crossFace` holds the player's cross colour. */
export function hint(cube, crossFace = "D") {
  const stage = cfopStage(cube.apply(ROTATION_TO_BOTTOM[crossFace]));
  let h;
  if (stage === "Solved") h = { stage, nextStep: null, shortest: { moves: [], optimal: true }, cfop: null };
  else {
    const cfop = solveCfop(cube, crossFace);
    h = { stage, nextStep: cfop.steps.find((s) => s.moves.length) || null, shortest: shortestSolution(cube), cfop };
  }
  h.text = () => hintText(h);
  return h;
}
