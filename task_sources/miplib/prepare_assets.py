"""Build two pinned MIPLIB assets using only Python's standard library.

Deliberately supports only the MPS subset actually found in the pinned files.
Unknown syntax fails closed. This does not execute any downloaded code.
"""
from pathlib import Path
from collections import Counter
import gzip
import hashlib
import json
import re
from fractions import Fraction

ROOT = Path(__file__).resolve().parent
INT = re.compile(r"[+-]?\d+\Z")
META = {
    "liu": {"solutionId": 6, "baseline": 1082, "date": "2026-09-22", "n": 1156, "m": 2178, "nnz": 10626, "binary": 1089,
            "submitter": "X. Liu", "solutionAttribution": "Yicheng Huang, Wenzhi Gao, Dongdong Ge, Madeleine Udell, Yinyu Ye; LLM4MIP"},
    "assign1-10-4": {"solutionId": 1, "baseline": 422, "date": "2018-10-13", "n": 572, "m": 582, "nnz": 28280, "binary": 520,
                     "submitter": "Robert Fourer", "solutionAttribution": "MIPLIB2017 problem selection; individual solver/author not stated"},
}


def integer(value):
    if not INT.fullmatch(value):
        raise ValueError("Non-integer MPS token unsupported by pinned converter: " + value)
    v = int(value)
    if abs(v) > 2**53 - 1:
        raise ValueError("MPS integer outside JSON safe-integer range")
    return v


def parse_mps(raw):
    section = None
    sections = []
    rows, variables, matrix, rhs, bounds = {}, {}, {}, {}, {}
    integer_mode = False
    rhs_set = bound_set = None
    name = None
    for lineno, line in enumerate(raw.decode("ascii").splitlines(), 1):
        if not line.strip() or line.startswith("*"):
            continue
        t = line.split()
        if not line[0].isspace():
            section = t[0]
            if section not in ["NAME", "ROWS", "COLUMNS", "RHS", "BOUNDS", "ENDATA"]:
                raise ValueError(f"Unsupported section {section} at {lineno}")
            sections.append(section)
            if section == "NAME":
                if len(t) != 2:
                    raise ValueError("Expected NAME and a single name")
                name = t[1]
            elif len(t) != 1:
                raise ValueError(f"Extra section header tokens at {lineno}")
            continue
        if section == "ROWS":
            if len(t) != 2 or t[0] not in ("N", "L", "E", "G") or t[1] in rows:
                raise ValueError(f"Invalid/duplicate ROWS entry at {lineno}")
            rows[t[1]] = t[0]
            matrix[t[1]] = {}
        elif section == "COLUMNS":
            if len(t) == 3 and t[1] == "'MARKER'":
                if t[2] == "'INTORG'" and not integer_mode:
                    integer_mode = True
                elif t[2] == "'INTEND'" and integer_mode:
                    integer_mode = False
                else:
                    raise ValueError(f"Invalid integer marker at {lineno}")
                continue
            if len(t) not in (3, 5):
                raise ValueError(f"Unsupported COLUMNS continuation/layout at {lineno}")
            var = t[0]
            kind = "integer" if integer_mode else "continuous"
            if var not in variables:
                variables[var] = kind
            elif variables[var] != kind:
                raise ValueError("Variable crosses integer marker boundary: " + var)
            for row, val in zip(t[1::2], t[2::2]):
                if row not in rows:
                    raise ValueError("Unknown row: " + row)
                matrix[row][var] = matrix[row].get(var, 0) + integer(val)
        elif section == "RHS":
            if len(t) not in (3, 5):
                raise ValueError(f"Unsupported RHS layout at {lineno}")
            if rhs_set is None:
                rhs_set = t[0]
            if rhs_set != t[0]:
                raise ValueError("Multiple RHS sets unsupported")
            for row, val in zip(t[1::2], t[2::2]):
                if row not in rows or row in rhs:
                    raise ValueError("Unknown/duplicate RHS row: " + row)
                rhs[row] = integer(val)
        elif section == "BOUNDS":
            # Both pinned files have only explicit upper bounds. Lower bounds
            # default to zero; every marked integer has an explicit UP 1.
            if len(t) != 4 or t[0] != "UP":
                raise ValueError(f"Unsupported bound syntax at {lineno}")
            if bound_set is None:
                bound_set = t[1]
            if bound_set != t[1] or t[2] not in variables or t[2] in bounds:
                raise ValueError("Multiple sets or unknown/duplicate bound")
            bounds[t[2]] = integer(t[3])
        else:
            raise ValueError(f"Unexpected data at {lineno}")
    if sections != ["NAME", "ROWS", "COLUMNS", "RHS", "BOUNDS", "ENDATA"] or integer_mode:
        raise ValueError("Unexpected section order or unclosed integer block")
    objectives = [r for r, typ in rows.items() if typ == "N"]
    if len(objectives) != 1 or objectives[0] in rhs:
        raise ValueError("Require one objective, no objective RHS/offset")
    objective = objectives[0]
    names = list(variables)
    index = {n: i for i, n in enumerate(names)}
    kinds = []
    for var in names:
        typ = variables[var]
        if typ == "integer":
            if bounds.get(var) != 1:
                raise ValueError("Require explicit UP 1 for every integer")
            typ = "binary"
        if bounds.get(var, 0) < 0:
            raise ValueError("Invalid default lower/explicit upper bound")
        kinds.append(typ)

    def terms(row):
        return [[index[v], c] for v, c in matrix[row].items() if c]

    model = {
        "schema": "miplib-linear-integer-coefficients/v1",
        "instance": name,
        "sourceMpsSha256": hashlib.sha256(raw).hexdigest(),
        "objective": {"sense": "min", "row": objective, "offset": 0, "terms": terms(objective)},
        "variables": {"names": names, "types": kinds, "lower": [0] * len(names), "upper": [bounds.get(v) for v in names]},
        "rows": [{"name": r, "sense": typ, "rhs": rhs.get(r, 0), "terms": terms(r)} for r, typ in rows.items() if r != objective],
        "features": {"sections": sections, "coefficientDomain": "integer", "rhsSet": rhs_set, "boundSet": bound_set,
                     "nonzeros": sum(len(terms(r)) for r in rows if r != objective)},
    }
    return model


def parse_solution(raw, model):
    values = {}
    for line in raw.decode("ascii").splitlines():
        if not line.strip():
            continue
        t = line.split()
        if len(t) != 2 or t[0] in values:
            raise ValueError("Malformed/duplicate solution entry")
        values[t[0]] = integer(t[1])
    claimed = values.pop("=obj=")
    names = model["variables"]["names"]
    if set(values) - set(names):
        raise ValueError("Unknown solution variable")
    return {"schema": "miplib-assignment/v1", "instance": model["instance"],
            "sourceMpsSha256": model["sourceMpsSha256"], "values": [str(values.get(n, 0)) for n in names]}, claimed


def check(model, submission):
    if not isinstance(submission, dict) or set(submission) != {"schema", "instance", "sourceMpsSha256", "values"}:
        return {"feasible": False, "reason": "shape"}
    if submission.get("schema") != "miplib-assignment/v1" or submission.get("instance") != model["instance"] or submission.get("sourceMpsSha256") != model["sourceMpsSha256"]:
        return {"feasible": False, "reason": "identity"}
    vals = submission.get("values")
    if not isinstance(vals, list) or len(vals) != len(model["variables"]["names"]):
        return {"feasible": False, "reason": "length"}
    # Decimal strings only; exact Fractions are independent of the JS design.
    grammar = re.compile(r"-?(?:0|[1-9]\d{0,23})(?:\.\d{1,12})?\Z")
    if any(not isinstance(s, str) or not grammar.fullmatch(s) for s in vals):
        return {"feasible": False, "reason": "decimal"}
    x = [Fraction(s) for s in vals]
    v = model["variables"]
    for i, value in enumerate(x):
        if value < v["lower"][i] or (v["upper"][i] is not None and value > v["upper"][i]):
            return {"feasible": False, "reason": "bound", "variable": v["names"][i]}
        if v["types"][i] in ("binary", "integer") and value.denominator != 1:
            return {"feasible": False, "reason": "integrality", "variable": v["names"][i]}
    for row in model["rows"]:
        activity = sum(c * x[i] for i, c in row["terms"])
        ok = activity == row["rhs"] if row["sense"] == "E" else activity <= row["rhs"] if row["sense"] == "L" else activity >= row["rhs"]
        if not ok:
            return {"feasible": False, "reason": "row", "row": row["name"], "activity": str(activity), "rhs": row["rhs"]}
    obj = model["objective"]["offset"] + sum(c * x[i] for i, c in model["objective"]["terms"])
    return {"feasible": True, "objective": str(obj), "verification": "exact-rational, zero tolerance"}


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n")


def main():
    reports = {}
    tests = []
    for name, meta in META.items():
        raw = gzip.decompress((ROOT / f"{name}.mps.gz").read_bytes())
        solname = f"{name}.best-{meta['solutionId']}.sol"
        sol = gzip.decompress((ROOT / (solname + ".gz")).read_bytes())
        (ROOT / f"{name}.mps").write_bytes(raw)
        (ROOT / solname).write_bytes(sol)
        model = parse_mps(raw)
        assignment, claimed = parse_solution(sol, model)
        assert len(model["variables"]["names"]) == meta["n"]
        assert len(model["rows"]) == meta["m"]
        assert model["features"]["nonzeros"] == meta["nnz"]
        assert Counter(model["variables"]["types"])["binary"] == meta["binary"]
        result = check(model, assignment)
        assert result["feasible"] and result["objective"] == str(claimed) == str(meta["baseline"]), result
        dump(ROOT / f"{name}.sparse.json", model)
        dump(ROOT / f"{name}.baseline.json", assignment)
        reports[name] = {**meta, "sense": "min", "status": "open", "baselineVerification": result,
                         "constraintTypes": dict(Counter(r["sense"] for r in model["rows"])),
                         "variableTypes": dict(Counter(model["variables"]["types"])),
                         "firstVariables": [{"name": model["variables"]["names"][i], "type": model["variables"]["types"][i], "lower": 0,
                                             "upper": model["variables"]["upper"][i], "baselineValue": assignment["values"][i]} for i in range(3)],
                         "firstConstraint": model["rows"][0], "objective": model["objective"]}
        tests.append({"id": name + "-baseline", "model": name + ".sparse.json", "base": name + ".baseline.json", "edits": [], "expected": result})
        for label, edits in [
            ("all-zero", [{"op": "fill", "value": "0"}]),
            ("missing-value", [{"op": "pop"}]),
            ("not-a-number", [{"op": "set", "index": 0, "value": "NaN"}]),
            ("negative-bound", [{"op": "set", "index": 0, "value": "-1"}]),
            ("fractional-binary", [{"op": "set", "index": model["variables"]["types"].index("binary"), "value": "0.5"}]),
            ("wrong-instance", [{"op": "instance", "value": "other"}]),
        ]:
            import copy
            candidate = copy.deepcopy(assignment)
            for edit in edits:
                if edit["op"] == "fill": candidate["values"] = [edit["value"]] * len(candidate["values"])
                elif edit["op"] == "pop": candidate["values"].pop()
                elif edit["op"] == "set": candidate["values"][edit["index"]] = edit["value"]
                elif edit["op"] == "instance": candidate["instance"] = edit["value"]
            result = check(model, candidate)
            assert not result["feasible"]
            tests.append({"id": name + "-" + label, "model": name + ".sparse.json", "base": name + ".baseline.json", "edits": edits, "expected": result})
    dump(ROOT / "verified-baselines.json", reports)
    dump(ROOT / "test-vectors.json", tests)
    print(json.dumps({name: {k: r[k] for k in ["n", "m", "nnz", "binary", "constraintTypes", "baselineVerification"]} for name, r in reports.items()}, indent=2))


if __name__ == "__main__":
    main()
