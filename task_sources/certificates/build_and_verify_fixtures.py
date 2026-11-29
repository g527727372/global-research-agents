#!/usr/bin/env python3
"""Deterministic published-baseline reproduction and verifier fixtures.

No candidate search is performed. The graph is reimplemented from the numerical
construction in Exoo & Kolokolnikov, arXiv:2611.09000v2, CC BY 4.0.
The toy inputs are original fixture serializations, not research solutions.
This is an independent local reference checker, not the website's verifier.
SPDX-License-Identifier: MIT (this implementation only)
"""
from collections import deque
from pathlib import Path
import hashlib
import json
import time

ROOT = Path(__file__).resolve().parent


def graph_check(value, *, max_n, degree, girth_required):
    n = value.get("n")
    edges = value.get("edges")
    if type(n) is not int or not 1 <= n <= max_n:
        return {"accepted": False, "reason": "vertex_count"}
    if not isinstance(edges, list) or len(edges) > 3 * max_n:
        return {"accepted": False, "reason": "edge_list"}
    adjacency = [set() for _ in range(n)]
    seen = set()
    for pair in edges:
        if not isinstance(pair, list) or len(pair) != 2:
            return {"accepted": False, "reason": "edge_format"}
        u, v = pair
        if any(type(x) is not int or not 0 <= x < n for x in pair):
            return {"accepted": False, "reason": "vertex_label"}
        if u == v:
            return {"accepted": False, "reason": "self_loop"}
        canonical = tuple(sorted((u, v)))
        if canonical in seen:
            return {"accepted": False, "reason": "duplicate_edge"}
        seen.add(canonical)
        adjacency[u].add(v)
        adjacency[v].add(u)
    if any(len(row) != degree for row in adjacency):
        return {"accepted": False, "reason": "degree"}
    reached = {0}
    queue = deque([0])
    while queue:
        u = queue.popleft()
        for v in adjacency[u]:
            if v not in reached:
                reached.add(v)
                queue.append(v)
    if len(reached) != n:
        return {"accepted": False, "reason": "disconnected"}
    shortest = n + 1
    for root in range(n):
        distance = [-1] * n
        parent = [-1] * n
        distance[root] = 0
        queue = deque([root])
        while queue:
            u = queue.popleft()
            for v in adjacency[u]:
                if distance[v] < 0:
                    parent[v] = u
                    distance[v] = distance[u] + 1
                    queue.append(v)
                elif parent[u] != v:
                    shortest = min(shortest, distance[u] + distance[v] + 1)
    accepted = shortest == girth_required
    return {"accepted": accepted, "reason": "accepted" if accepted else "girth",
            "n": n, "m": len(seen), "degree": degree, "girth": shortest}


def code_check(value, *, n, k, minimum_distance):
    rows = value.get("rows")
    if not isinstance(rows, list) or len(rows) != k:
        return {"accepted": False, "reason": "row_count"}
    if not 1 <= k <= 20 or not 1 <= n <= 100:
        return {"accepted": False, "reason": "unsupported_verification_size"}
    if any(not isinstance(s, str) or len(s) != n for s in rows):
        return {"accepted": False, "reason": "row_length"}
    if any(set(s) - {"0", "1"} for s in rows):
        return {"accepted": False, "reason": "non_binary"}
    integers = [int(s, 2) for s in rows]
    pivots = {}
    for original in integers:
        row = original
        while row:
            pivot = row.bit_length() - 1
            if pivot not in pivots:
                pivots[pivot] = row
                break
            row ^= pivots[pivot]
    rank = len(pivots)
    if rank != k:
        return {"accepted": False, "reason": "rank", "rank": rank}
    word = 0
    best = n + 1
    best_message = 0
    best_word = 0
    # Enumerate all nonzero messages in Gray-code order using one XOR per step.
    for i in range(1, 1 << k):
        toggled_row = (i & -i).bit_length() - 1
        word ^= integers[toggled_row]
        weight = word.bit_count()
        if weight < best:
            best = weight
            best_message = i ^ (i >> 1)
            best_word = word
    accepted = best >= minimum_distance
    return {"accepted": accepted,
            "reason": "accepted" if accepted else "minimum_distance",
            "n": n, "rank": rank, "minimum_distance": best,
            "enumerated_nonzero_messages": (1 << k) - 1,
            "minimum_weight_message": "".join(str((best_message >> j) & 1) for j in range(k)),
            "minimum_weight_codeword": format(best_word, f"0{n}b")}


def published_graph_372():
    # Leaf orbits of the permutation in the paper's Table 1.
    orbits = [
        [94,170,138,106,162,130,98,166,134,102,158,126],
        [95,171,139,107,163,131,99,167,135,103,159,127],
        [96,172,140,108,164,132,100,168,136,104,160,128],
        [97,173,141,109,165,133,101,169,137,105,161,129],
        [110,186,154,122,178,146,114,182,150,118,174,142],
        [111,187,155,123,179,147,115,183,151,119,175,143],
        [112,188,156,124,180,148,116,184,152,120,176,144],
        [113,189,157,125,181,149,117,185,153,121,177,145],
    ]
    slots = [(0,0,6),(0,0,1),(1,4,1),(1,7,0),(2,3,3),(2,3,4),
             (3,5,3),(3,6,10),(4,1,9),(4,7,7),(5,2,7),(5,6,9),
             (6,2,0),(6,5,4),(7,1,10),(7,4,6)]
    edges = []
    for offset in (0, 190):
        edges.extend((offset, offset + child) for child in (1, 2, 3))
        for node in range(1, 94):
            edges.append((offset + node, offset + 2 * node + 2))
            edges.append((offset + node, offset + 2 * node + 3))
    for a, b, power in slots:
        for t in range(12):
            edges.append((orbits[a][t], 190 + orbits[b][(t + power) % 12]))
    removed = {0, 1, 2, 3, 190, 191, 192, 193}
    edges = [(a, b) for a, b in edges if a not in removed and b not in removed]
    edges.extend([(4,197),(5,196),(6,199),(7,198),(8,195),(9,194)])
    remaining = list(range(4, 190)) + list(range(194, 380))
    names = {old: new for new, old in enumerate(remaining)}
    return {"n": 372,
            "edges": sorted([sorted((names[a], names[b])) for a, b in edges]),
            "role": "published baseline; not an improvement submission",
            "source": "https://arxiv.org/html/2611.09000v2",
            "attribution": "Geoffrey Exoo and Theodore Kolokolnikov, A Trivalent Graph of Girth 14 and Order 372, arXiv:2611.09000v2 (2026).",
            "license": "CC-BY-4.0",
            "modifications": "Independent implementation of Tables 1 and 2 and the excision step; remaining vertex labels renumbered consecutively 0..371."}


def write_json(name, value):
    path = ROOT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    return path


def main():
    petersen_edges = sorted({tuple(sorted((i, (i + 1) % 5))) for i in range(5)} |
                            {(i, i + 5) for i in range(5)} |
                            {tuple(sorted((i + 5, 5 + (i + 2) % 5))) for i in range(5)})
    petersen = {"n": 10, "edges": [list(e) for e in petersen_edges],
                "fixture_only": True, "not_a_research_solution": True}
    k4 = {"n": 4, "edges": [[i,j] for i in range(4) for j in range(i + 1,4)],
          "fixture_only": True, "not_a_research_solution": True}
    disconnected = {"n": 20,
                    "edges": petersen["edges"] + [[a+10,b+10] for a,b in petersen["edges"]],
                    "fixture_only": True, "not_a_research_solution": True}
    graph_fixtures = [
        ("petersen_valid", petersen, 10, "accepted"),
        ("k4_short_cycle_invalid", k4, 10, "girth"),
        ("disconnected_petersens_invalid", disconnected, 20, "disconnected"),
        ("missing_edge_invalid", {**petersen, "edges": petersen["edges"][:-1]}, 10, "degree"),
        ("reversed_duplicate_invalid", {**petersen, "edges": petersen["edges"] + [list(reversed(petersen["edges"][0]))]}, 10, "duplicate_edge"),
        ("self_loop_invalid", {**petersen, "edges": petersen["edges"] + [[0,0]]}, 10, "self_loop"),
    ]
    code = {"rows": ["1000110", "0100101", "0010011", "0001111"],
            "fixture_only": True, "not_a_research_solution": True}
    code_fixtures = [
        ("hamming_7_4_3_valid", code, 7, 4, 3, "accepted"),
        ("rank_deficient_invalid", {**code, "rows": code["rows"][:3] + [code["rows"][2]]}, 7,4,3,"rank"),
        ("distance_one_invalid", {**code, "rows": ["1000000","0100000","0010000","0001000"]},7,4,3,"minimum_distance"),
        ("short_row_invalid", {**code, "rows": ["100011"]+code["rows"][1:]},7,4,3,"row_length"),
        ("nonbinary_invalid", {**code, "rows": ["1000112"]+code["rows"][1:]},7,4,3,"non_binary"),
        ("full_size_high_row_weights_invalid", {
            "rows": ["".join("1" if i == j else "0" for j in range(20)) + "1"*80 for i in range(20)],
            "fixture_only": True, "not_a_research_solution": True,
            "explanation": "Each row has weight 81, but XOR of two rows has weight 2."},100,20,35,"minimum_distance"),
    ]
    report = {"scope": "deterministic verifier tests, not candidate search", "fixtures": []}
    for name, value, max_n, expected in graph_fixtures:
        path = write_json(f"fixtures/graph_{name}.json", value)
        result = graph_check(value, max_n=max_n, degree=3, girth_required=5)
        assert result["reason"] == expected, (name, result)
        report["fixtures"].append({"file": str(path.relative_to(ROOT)),
                                   "fixture_parameters": {"max_n":max_n,"degree":3,"girth_required":5},
                                   "expected_reason": expected, "observed": result})
    for name, value, n, k, target, expected in code_fixtures:
        path = write_json(f"fixtures/code_{name}.json", value)
        start = time.perf_counter()
        result = code_check(value, n=n,k=k,minimum_distance=target)
        elapsed = time.perf_counter() - start
        assert result["reason"] == expected, (name, result)
        if name == "full_size_high_row_weights_invalid":
            assert result["minimum_distance"] == 2
        report["fixtures"].append({"file":str(path.relative_to(ROOT)),
                                   "fixture_parameters":{"n":n,"k":k,"minimum_distance":target},
                                   "expected_reason":expected,"observed":result,"elapsed_seconds":elapsed})
    baseline = published_graph_372()
    path = write_json("baseline_graph_372.json", baseline)
    start = time.perf_counter()
    result = graph_check(baseline,max_n=372,degree=3,girth_required=14)
    assert result["accepted"] and result["m"] == 558, result
    report["baseline_graph"] = {"file":path.name,"observed":result,
                                "elapsed_seconds":time.perf_counter()-start,
                                "research_task_acceptance":False,
                                "research_rejection_reason":"372 equals the baseline; strict improvement requires n<372",
                                "sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    write_json("fixture_report.json",report)
    print(json.dumps({"fixture_count":len(report["fixtures"]),"published_baseline":report["baseline_graph"]},ensure_ascii=False))


if __name__ == "__main__":
    main()
