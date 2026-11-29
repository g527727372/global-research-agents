"""Bounded F015-M01 reproduction. Original code: MIT; see NOTICE.md."""
import hashlib
import importlib.metadata
import itertools
import json
import math
import platform
import resource
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy as np
import pymatching
import stim


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def groups(instruction):
    result = [[]]
    for target in instruction.targets_copy():
        if target.is_separator():
            result.append([])
        else:
            result[-1].append(target)
    return result


def support(targets):
    """XOR repeated detector targets; logical targets are retained separately."""
    detectors, logicals = set(), set()
    for target in targets:
        dest = detectors if target.is_relative_detector_id() else logicals
        value = target.val
        dest.symmetric_difference_update({value})
    return detectors, logicals


def pair_distribution(mechanisms, i, j, exact=False):
    one = Fraction(1) if exact else 1.0
    a = b = ab = one
    for probability, detectors in mechanisms:
        probability = Fraction(str(probability)) if exact else probability
        factor = one - 2 * probability
        x, y = i in detectors, j in detectors
        if x:
            a *= factor
        if y:
            b *= factor
        if x != y:
            ab *= factor
    return [(one + a + b + ab) / 4, (one + a - b - ab) / 4,
            (one - a + b - ab) / 4, (one - a - b + ab) / 4]


def main(out):
    started = time.perf_counter()
    out.mkdir(parents=True, exist_ok=True)
    config = dict(code_task='surface_code:rotated_memory_x', distance=3, rounds=3,
                  after_clifford_depolarization=0.001,
                  before_round_data_depolarization=0.001,
                  before_measure_flip_probability=0.001,
                  after_reset_flip_probability=0.001)
    circuit = stim.Circuit.generated(**config)
    dem = circuit.detector_error_model(decompose_errors=True).flattened()
    circuit.to_file(out / 'circuit.stim')
    dem.to_file(out / 'correlated.dem')
    independent = stim.DetectorErrorModel()
    correlated_terms, joint_mechanisms, split_mechanisms = [], [], []
    error_count = 0
    for index, instruction in enumerate(dem):
        if instruction.type != 'error':
            independent.append(instruction)
            continue
        error_count += 1
        probability = instruction.args_copy()[0]
        parts = groups(instruction)
        all_targets = [t for part in parts for t in part]
        joint_mechanisms.append((probability, support(all_targets)[0]))
        for part in parts:
            independent.append('error', probability, part)
            detectors, _ = support(part)
            assert 0 < len(detectors) <= 2, 'Require graphlike nonempty components'
            split_mechanisms.append((probability, detectors))
        if len(parts) > 1:
            precise_instruction = stim.DetectorErrorModel()
            precise_instruction.append(instruction)
            correlated_terms.append(dict(instruction_index=index, probability=probability,
                instruction=str(precise_instruction).strip(), components=[dict(
                    targets=[str(t) for t in part], detectors=sorted(support(part)[0]),
                    logicals=sorted(support(part)[1])) for part in parts]))
    independent.to_file(out / 'independent_edges.dem')
    (out / 'correlated_terms.json').write_text(json.dumps(correlated_terms, indent=2) + '\n')
    # Prefer two disjoint, two-detector components to make the small example unambiguous.
    selected = next(t for t in correlated_terms if len(t['components']) == 2
                    and all(len(c['detectors']) == 2 for c in t['components'])
                    and set(t['components'][0]['detectors']).isdisjoint(t['components'][1]['detectors']))
    p = Fraction(str(selected['probability']))
    exact_joint = [1-p, Fraction(0), Fraction(0), p]
    exact_split = [(1-p)**2, (1-p)*p, p*(1-p), p*p]
    toy_tv = sum(abs(x-y) for x, y in zip(exact_joint, exact_split)) / 2
    assert toy_tv == 2*p*(1-p)
    toy = dict(source=selected, order=['00', '01', '10', '11'],
               correlated=[str(x) for x in exact_joint],
               independent=[str(x) for x in exact_split],
               joint_event_probability=float(p), independent_joint_probability=float(p*p),
               joint_probability_ratio=float(1/p), total_variation=float(toy_tv),
               covariance=float(p*(1-p)),
               interpretation='One isolated original DEM Bernoulli mechanism, all other mechanisms disabled; not the full-circuit logical error rate.')
    # Scan actual full-DEM detector pairs, then recompute the largest discrepancy exactly.
    best = None
    for i, j in itertools.combinations(range(dem.num_detectors), 2):
        a = pair_distribution(joint_mechanisms, i, j)
        b = pair_distribution(split_mechanisms, i, j)
        tv = sum(abs(x-y) for x, y in zip(a, b))/2
        if best is None or tv > best[0]:
            best = tv, i, j
    _, i, j = best
    a = pair_distribution(joint_mechanisms, i, j, True)
    b = pair_distribution(split_mechanisms, i, j, True)
    tv = sum(abs(x-y) for x, y in zip(a, b))/2
    assert tv > 0
    assert a[2]+a[3] == b[2]+b[3] and a[1]+a[3] == b[1]+b[3]
    full_pair = dict(detectors=[i, j], order=['00', '01', '10', '11'],
                     correlated=[float(x) for x in a], independent=[float(x) for x in b],
                     correlated_exact=[str(x) for x in a], independent_exact=[str(x) for x in b],
                     total_variation=float(tv), detector_marginals_preserved=True,
                     exact_probability_convention='Fraction(str(binary64 DEM instruction probability)); exact for this rationalized frozen model.')
    # Integration baseline, no tuning: identical sampled shots decoded both ways.
    matching = pymatching.Matching.from_detector_error_model(dem)
    split_matching = pymatching.Matching.from_detector_error_model(independent)
    assert matching.edges() == split_matching.edges()
    samples = []
    for seed in [20261129, 20261130, 20261131]:
        detectors, observables = circuit.compile_detector_sampler(seed=seed).sample(
            shots=20000, separate_observables=True)
        prediction = matching.decode_batch(detectors)
        split_prediction = split_matching.decode_batch(detectors)
        assert np.array_equal(prediction, split_prediction), 'Check PyMatching independent reference correspondence'
        errors = int(np.any(prediction != observables, axis=1).sum())
        for name, array in [('dets', detectors), ('obs', observables), ('pred', prediction)]:
            (out / f'{seed}.{name}.b8').write_bytes(np.packbits(array, axis=1, bitorder='little').tobytes())
        samples.append(dict(seed=seed, shots=20000, logical_failures=errors,
            syndrome_sha256=hashlib.sha256(detectors.tobytes()).hexdigest(),
            observables_sha256=hashlib.sha256(observables.tobytes()).hexdigest(),
            predictions_identical=True, file_format='row-major packed little-endian bits, Stim b8'))
    n, k = sum(s['shots'] for s in samples), sum(s['logical_failures'] for s in samples)
    z = 1.959963984540054
    center = (k/n+z*z/(2*n))/(1+z*z/n)
    half = z*math.sqrt(k/n*(1-k/n)/n+z*z/(4*n*n))/(1+z*z/n)
    results = dict(task_id='F015-M01', kind='baseline reproduction and scoped correlation audit',
        config=config, stim=stim.__version__, pymatching=pymatching.__version__,
        qubits=circuit.num_qubits, detectors=dem.num_detectors, observables=dem.num_observables,
        original_dem_error_instructions=error_count, correlated_instructions=len(correlated_terms),
        split_edge_instructions=len(split_mechanisms), isolated_mechanism=toy,
        reference_graph_edges=len(matching.edges()), reference_graphs_exactly_equal=True,
        full_model_detector_pair=full_pair, samples=samples,
        baseline=dict(shots=n, failures=k, rate=k/n, wilson_95=[center-half, center+half],
                      interpretation='Independent-MWPM baseline only; no claimed decoder improvement.'),
        frozen_files={f.name:sha(f) for f in sorted(out.iterdir()) if f.is_file()
                      and (f.suffix in ['.b8', '.stim', '.dem'] or f.name=='correlated_terms.json')},
        limitations=['Known independent-edge approximation, not a new discovery or library defect.',
                     'One X-memory surface-code circuit, one noise point, distance 3 and 3 rounds.',
                     'The isolated-mechanism example is not a full-circuit logical failure probability.',
                     'No correlation-aware decoder evaluated; no threshold, optimality or superiority claim.',
                     'Seeded Stim samples are reproducible only under the pinned build, machine/instruction set and call pattern.',
                     'Envelope validation and same-author replay do not constitute independent-owner scientific review.'])
    (out / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    env = dict(python=sys.version, platform=platform.platform(), machine=platform.machine(),
               packages={p:importlib.metadata.version(p) for p in ['stim','pymatching','numpy','scipy','networkx']},
               wall_seconds=time.perf_counter()-started, cpu_cores=1,
               max_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, gpu=0)
    (out / 'environment.json').write_text(json.dumps(env, indent=2) + '\n')
    print(json.dumps({key:results[key] for key in ['task_id','detectors','original_dem_error_instructions','correlated_instructions','split_edge_instructions','baseline']}, indent=2))
    print('Isolated joint ratio:', toy['joint_probability_ratio'], 'Full-pair TV:', float(tv))


if __name__ == '__main__':
    main(Path(sys.argv[1] if len(sys.argv)>1 else 'output'))
