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


if __name__ == '__main__':
 import urllib.request
 spec=json.loads((ROOT/'task.json').read_text())
 raw=gzip.decompress(urllib.request.urlopen(spec['source_download'],timeout=60).read())
 if hashlib.sha256(raw).hexdigest()!=spec['source_mps_sha256']:raise SystemExit('Upstream source hash mismatch; stop.')
 m=parse_mps(raw)
 inp={'variables':[{'name':n,'integer':m['variables']['types'][i]!='continuous','lower':m['variables']['lower'][i],'upper':m['variables']['upper'][i]} for i,n in enumerate(m['variables']['names'])], 'rows':m['rows'],'objective':m['objective'],'source_mps_sha256':m['sourceMpsSha256']}
 out=(json.dumps(inp,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
 if hashlib.sha256(out).hexdigest()!=spec['input_sha256']:raise SystemExit('Normalized input hash mismatch; stop.')
 (ROOT/'input.json').write_bytes(out)
 print('Downloaded from original publisher; pinned source and local input hashes verified.')
