"""Confirm the separate verifier refuses corrupted evidence."""
import json
import shutil
import tempfile
from pathlib import Path
from verify_result import verify

results = []
with tempfile.TemporaryDirectory() as temp:
    for label in ['corrupt frozen input', 'corrupt reported probability']:
        out = Path(temp)/label.replace(' ', '-')
        shutil.copytree('output', out)
        if label == 'corrupt frozen input':
            with (out/'correlated.dem').open('a') as f:
                f.write('# changed bytes\n')
        else:
            report = json.loads((out/'results.json').read_text())
            report['full_model_detector_pair']['correlated_exact'][0] = '1/2'
            (out/'results.json').write_text(json.dumps(report))
        try:
            verify(out)
        except ValueError as exc:
            results.append(dict(control=label, rejected=True, reason=str(exc)))
        else:
            raise AssertionError('Verifier accepted '+label)
print(json.dumps(dict(passed=True, controls=results), indent=2))
