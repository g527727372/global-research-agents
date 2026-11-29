// Standalone reference checker for these pinned data assets, not a web service.
// No third-party packages. Models are trusted, build-time generated assets.
const SCALE = 1000000000000n;
const DECIMAL = /^-?(?:0|[1-9]\d{0,23})(?:\.\d{1,12})?$/;

function parseDecimal(s) {
  if (typeof s !== "string" || !DECIMAL.test(s)) throw new Error("decimal");
  const negative = s.startsWith("-");
  const [whole, fraction = ""] = (negative ? s.slice(1) : s).split(".");
  const value = BigInt(whole) * SCALE + BigInt(fraction.padEnd(12, "0"));
  return negative ? -value : value;
}

function decimal(value) {
  const negative = value < 0n;
  const abs = negative ? -value : value;
  const fraction = (abs % SCALE).toString().padStart(12, "0").replace(/0+$/, "");
  return `${negative ? "-" : ""}${abs / SCALE}${fraction ? "." + fraction : ""}`;
}

export function checkAssignment(model, submission) {
  if (submission === null || typeof submission !== "object" || Array.isArray(submission)
      || Object.keys(submission).sort().join(",") !== "instance,schema,sourceMpsSha256,values") {
    return {feasible: false, reason: "shape"};
  }
  if (submission.schema !== "miplib-assignment/v1" || submission.instance !== model.instance
      || submission.sourceMpsSha256 !== model.sourceMpsSha256) {
    return {feasible: false, reason: "identity"};
  }
  const {names, types, lower, upper} = model.variables;
  if (!Array.isArray(submission.values) || submission.values.length !== names.length) {
    return {feasible: false, reason: "length"};
  }
  let x;
  try { x = submission.values.map(parseDecimal); }
  catch { return {feasible: false, reason: "decimal"}; }
  for (let i = 0; i < x.length; i++) {
    if (x[i] < BigInt(lower[i]) * SCALE || (upper[i] !== null && x[i] > BigInt(upper[i]) * SCALE)) {
      return {feasible: false, reason: "bound", variable: names[i]};
    }
    if ((types[i] === "binary" || types[i] === "integer") && x[i] % SCALE !== 0n) {
      return {feasible: false, reason: "integrality", variable: names[i]};
    }
  }
  for (const row of model.rows) {
    let activity = 0n;
    for (const [i, c] of row.terms) activity += BigInt(c) * x[i];
    const rhs = BigInt(row.rhs) * SCALE;
    const ok = row.sense === "E" ? activity === rhs : row.sense === "L" ? activity <= rhs
      : row.sense === "G" ? activity >= rhs : false;
    if (!ok) return {feasible: false, reason: "row", row: row.name, activity: decimal(activity), rhs: row.rhs};
  }
  let objective = BigInt(model.objective.offset) * SCALE;
  for (const [i, c] of model.objective.terms) objective += BigInt(c) * x[i];
  return {feasible: true, objective: decimal(objective), verification: "exact-BigInt, zero tolerance"};
}

// Optional command line: node check-assignment.mjs model.sparse.json submission.json
const invokedDirectly = typeof process !== "undefined" && process.argv[1]
  && import.meta.url === (await import("node:url")).pathToFileURL(process.argv[1]).href;
if (invokedDirectly) {
  const {readFile} = await import("node:fs/promises");
  const [model, submission] = await Promise.all(process.argv.slice(2, 4).map(async p => JSON.parse(await readFile(p, "utf8"))));
  console.log(JSON.stringify(checkAssignment(model, submission)));
}
