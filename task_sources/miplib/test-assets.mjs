// Tests only the locally authored reference checker against independently
// generated Python Fraction outcomes. Does not run downloaded project code.
import {readFile} from "node:fs/promises";
import assert from "node:assert/strict";
import {checkAssignment} from "./check-assignment.mjs";
const read = async name => JSON.parse(await readFile(new URL(name, import.meta.url), "utf8"));
const tests = await read("test-vectors.json");
for (const test of tests) {
  const model = await read(test.model);
  const assignment = await read(test.base);
  for (const edit of test.edits) {
    if (edit.op === "fill") assignment.values.fill(edit.value);
    else if (edit.op === "pop") assignment.values.pop();
    else if (edit.op === "set") assignment.values[edit.index] = edit.value;
    else if (edit.op === "instance") assignment.instance = edit.value;
    else throw new Error("Unknown test edit");
  }
  const actual = checkAssignment(model, assignment);
  const {verification: ignored1, ...a} = actual;
  const {verification: ignored2, ...b} = test.expected;
  assert.deepEqual(a, b, test.id);
  console.log(test.id, actual.feasible ? "PASS feasible " + actual.objective : "PASS rejected " + actual.reason);
}
// Tiny independent fixtures cover arithmetic/boundaries that happen not to
// appear in the two all-integer published incumbent assignments.
const tiny = {instance: "tiny", sourceMpsSha256: "fixture", variables: {names: ["x", "y"], types: ["binary", "continuous"], lower: [0, 0], upper: [1, null]}, rows: [{name: "eq", sense: "E", rhs: 1, terms: [[0, 1], [1, 2]]}], objective: {sense: "min", offset: 0, terms: [[0, 3], [1, 2]]}};
const candidate = values => ({schema: "miplib-assignment/v1", instance: "tiny", sourceMpsSha256: "fixture", values});
assert.equal(checkAssignment(tiny, candidate(["0", "0.5"])).objective, "1");
assert.equal(checkAssignment(tiny, candidate(["0", "0.500000000001"])).reason, "row");
assert.equal(checkAssignment(tiny, candidate(["0", "0.499999999999"])).reason, "row");
assert.equal(checkAssignment(tiny, candidate(["0.000000000001", "0.5"])).reason, "integrality");
assert.equal(checkAssignment(tiny, candidate(["1.000000000001", "0"])).reason, "bound");
assert.equal(checkAssignment(tiny, candidate(["0", "0.0000000000001"])).reason, "decimal");
assert.equal(checkAssignment(tiny, candidate(["0", "1e999999"])).reason, "decimal");
assert.equal(checkAssignment(tiny, candidate(["0", "Infinity"])).reason, "decimal");
assert.equal(checkAssignment(tiny, candidate([0, "0.5"])).reason, "decimal");
assert.equal(checkAssignment(tiny, {...candidate(["0", "0.5"]), objective: "-999"}).reason, "shape");
assert.equal(checkAssignment(tiny, candidate(["0", "999999999999999999999999"])).reason, "row");
console.log("11 tiny arithmetic/input-shape fixtures PASS");
