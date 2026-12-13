"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const html = fs.readFileSync(path.join(
  __dirname, "../../notes/graph-theory/six-dot-triangle-game/six-dots-one-triangle.html",
), "utf8");
const source = html.match(/<script id="engine">([\s\S]*?)<\/script>/);
assert.ok(source, "the offline HTML must expose its rule script");
const sandbox = vm.createContext({});
vm.runInContext(source[1], sandbox);
const {allEdges, edgeKey, triangle, outcome, fiveColor} = sandbox;

function countTriangleFree(n) {
  const edges = allEdges(n);
  let count = 0;
  for (let mask = 0; mask < 2 ** edges.length; mask++) {
    const colors = new Map(edges.map(([a, b], j) => [
      edgeKey(a, b), mask & (1 << j) ? "red" : "blue",
    ]));
    if (!triangle(n, colors, "red") && !triangle(n, colors, "blue")) count++;
  }
  return count;
}

test("five dots admit exactly twelve labeled triangle-free colorings", () => {
  assert.equal(countTriangleFree(5), 12);
});

test("six dots admit no triangle-free coloring", () => {
  assert.equal(countTriangleFree(6), 0);
});

test("completing the same triangle wins in notebook mode but loses in Sim", () => {
  const moves = [[0, 1], [3, 4], [1, 2], [4, 5], [0, 2]].map(([a, b], i) => ({
    a, b, color: i % 2 ? "blue" : "red",
  }));
  assert.equal(outcome(6, moves.slice(0, -1), "win").winner, null);
  assert.equal(outcome(6, moves, "win").winner, "red");
  assert.equal(outcome(6, moves, "lose").winner, "blue");
});

test("alternating rim and star moves produce a five-dot draw in either mode", () => {
  const red = allEdges(5).filter(([a, b]) => fiveColor(a, b) === "red");
  const blue = allEdges(5).filter(([a, b]) => fiveColor(a, b) === "blue");
  assert.equal(red.length, 5);
  assert.equal(blue.length, 5);
  const moves = red.flatMap(([a, b], i) => [
    {a, b, color: "red"}, {a: blue[i][0], b: blue[i][1], color: "blue"},
  ]);
  for (const mode of ["win", "lose"]) {
    for (let j = 1; j <= moves.length; j++) {
      assert.equal(outcome(5, moves.slice(0, j), mode).winner, null);
    }
    assert.equal(outcome(5, moves, mode).draw, true);
  }
});
