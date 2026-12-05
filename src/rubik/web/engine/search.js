/*
 * search.js — IDA* over an implicit state space (port of rubik/search.py).
 *
 * States are any values; `apply(state, move)` generates neighbours on demand and
 * `isGoal(state)` recognises the goal. With an admissible heuristic (never larger
 * than the true distance), cutting branches where depth + h > limit keeps the first
 * solution optimal.
 */
import { AXIS } from "./notation.js";

const FIRST_OF_PAIR = "URF";

/** Same face twice, or opposite faces in the "wrong" order (only U-D, R-L, F-B). */
export function isRedundant(previous, move) {
  if (previous === null) return false;
  const p = previous[0], m = move[0];
  if (p === m) return true;
  return AXIS[p] === AXIS[m] && !FIRST_OF_PAIR.includes(p);
}

/** Iterative-deepening A* (Korf, 1985). Returns {path, nodes}; path is null if not found. */
export function idaStar(start, isGoal, moves, apply, heuristic, maxDepth = 20) {
  const path = [];
  let nodes = 0;
  function dfs(state, depthLeft, last) {
    if (isGoal(state)) return true;
    if (depthLeft === 0 || heuristic(state) > depthLeft) return false;
    nodes++;
    for (const move of moves) {
      if (isRedundant(last, move)) continue;
      path.push(move);
      if (dfs(apply(state, move), depthLeft - 1, move)) return true;
      path.pop();
    }
    return false;
  }
  for (let limit = heuristic(start); limit <= maxDepth; limit++) {
    if (dfs(start, limit, null)) return { path: [...path], nodes };
  }
  return { path: null, nodes };
}

/** IDA* with h = 0: iterative-deepening depth-first search. */
export const iddfs = (start, isGoal, moves, apply, maxDepth = 8) =>
  idaStar(start, isGoal, moves, apply, () => 0, maxDepth);
