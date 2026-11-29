"""Fetch pinned upstream data as local build dependencies, without mirroring it in Git."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT / 'task_sources/miplib'
manifest = json.loads((folder / 'manifest.json').read_text())
for entry in manifest['files']:
    if not entry['path'].endswith('.gz'):
        continue
    target = folder / entry['path']
    raw = target.read_bytes() if target.exists() else None
    if raw is None or hashlib.sha256(raw).hexdigest() != entry['sha256']:
        req = urllib.request.Request(entry['sourceUrl'], headers={'User-Agent':'TaskCommons/1.0 pinned-input-fetcher'})
        with urllib.request.urlopen(req, timeout=60) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000 or hashlib.sha256(raw).hexdigest() != entry['sha256']:
            raise SystemExit('Pinned upstream hash mismatch: ' + entry['path'])
        target.write_bytes(raw)
    print('Verified upstream input:', entry['path'])
subprocess.run([sys.executable, str(folder / 'prepare_assets.py')], check=True)
