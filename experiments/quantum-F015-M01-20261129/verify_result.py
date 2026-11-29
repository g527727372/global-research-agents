"""Separate implementation: direct 4-state convolution, no experiment imports."""
import hashlib
import json
import re
import sys
from fractions import Fraction
from pathlib import Path


def distribution(text, pair, split):
    state = [Fraction(1), Fraction(0), Fraction(0), Fraction(0)]
    for line in text.splitlines():
        match = re.fullmatch(r'error\(([^)]+)\) (.*)', line)
        if match is None:
            continue
        probability = Fraction(str(float(match.group(1))))
        chunks = match.group(2).split('^') if split else [match.group(2)]
        for chunk in chunks:
            mask = 0
            for index in map(int, re.findall(r'\bD(\d+)\b', chunk)):
                if index == pair[0]:
                    mask ^= 2
                if index == pair[1]:
                    mask ^= 1
            state = [state[k]*(1-probability)+state[k ^ mask]*probability for k in range(4)]
    return state


def verify(out):
    report = json.loads((out/'results.json').read_text())
    checks = []
    def check(condition, label):
        if not condition:
            raise ValueError(label)
        checks.append(label)
    for name, expected in report['frozen_files'].items():
        check(hashlib.sha256((out/name).read_bytes()).hexdigest() == expected, 'hash '+name)
    pair = report['full_model_detector_pair']['detectors']
    dem = (out/'correlated.dem').read_text()
    actual = distribution(dem, pair, False)
    split = distribution(dem, pair, True)
    check(actual == [Fraction(x) for x in report['full_model_detector_pair']['correlated_exact']],
          'direct convolution matches exact correlated distribution')
    check(split == [Fraction(x) for x in report['full_model_detector_pair']['independent_exact']],
          'direct convolution matches exact independent distribution')
    check(distribution((out/'independent_edges.dem').read_text(), pair, False) == split,
          'independent DEM file reproduces split distribution')
    check(sum(actual) == sum(split) == 1, 'normalized exact full-model distributions')
    check(actual[2]+actual[3] == split[2]+split[3] and actual[1]+actual[3] == split[1]+split[3],
          'individual detector marginals preserved exactly')
    check(actual != split, 'full-model joint detector distribution changes')
    source = report['isolated_mechanism']['source']
    check(source['instruction'] in dem.splitlines(), 'isolated mechanism comes from frozen DEM')
    p = Fraction(str(source['probability']))
    isolated = distribution(source['instruction'], pair=source['components'][0]['detectors'][:1]
                            +source['components'][1]['detectors'][:1], split=False)
    isolated_split = distribution(source['instruction'], pair=source['components'][0]['detectors'][:1]
                                  +source['components'][1]['detectors'][:1], split=True)
    check(isolated == [1-p, 0, 0, p], 'isolated mechanism: direct enumeration has only 00 and 11')
    check(isolated_split == [(1-p)**2, (1-p)*p, p*(1-p), p*p],
          'independent approximation introduces singleton events')
    check(isolated == [Fraction(x) for x in report['isolated_mechanism']['correlated']], 'reported isolated exact distribution')
    check(isolated_split == [Fraction(x) for x in report['isolated_mechanism']['independent']], 'reported isolated independent distribution')
    check(distribution('error(0) D0 ^ D1', [0, 1], False) == distribution('error(0) D0 ^ D1', [0, 1], True),
          'zero-noise boundary control')
    check(distribution('error(0.1) D0 D1', [0, 1], False) == distribution('error(0.1) D0 D1', [0, 1], True),
          'single graphlike edge is not split into independent detectors')
    check(sum(s['logical_failures'] for s in report['samples']) == report['baseline']['failures'], 'failure-count aggregation')
    import numpy as np
    import pymatching
    import stim
    matching = pymatching.Matching.from_detector_error_model(stim.DetectorErrorModel(dem))
    split_matching = pymatching.Matching.from_detector_error_model(
        stim.DetectorErrorModel((out/'independent_edges.dem').read_text()))
    check(matching.edges() == split_matching.edges(), 'reference matching graphs exactly equal')
    for sample in report['samples']:
        seed, shots = sample['seed'], sample['shots']
        def read(name, bits):
            packed = np.frombuffer((out/f'{seed}.{name}.b8').read_bytes(), dtype=np.uint8)
            return np.unpackbits(packed.reshape(shots, (bits+7)//8), axis=1,
                                 bitorder='little')[:, :bits].astype(bool)
        detectors = read('dets', report['detectors'])
        observables = read('obs', report['observables'])
        predictions = matching.decode_batch(detectors)
        check(np.array_equal(predictions, read('pred', report['observables'])), f'replay saved predictions {seed}')
        check(int(np.any(predictions != observables, axis=1).sum()) == sample['logical_failures'], f'replay saved failure count {seed}')
    result = dict(passed=True, check_count=len(checks), checks=checks,
                  method='direct exact rational XOR convolution, separate from Fourier-moment implementation',
                  reviewer='same author; not independent-owner review')
    return result


if __name__ == '__main__':
    print(json.dumps(verify(Path(sys.argv[1] if len(sys.argv)>1 else 'output')), indent=2))
