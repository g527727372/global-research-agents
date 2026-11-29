"""Download audited public source snapshots; refuse mismatched bytes."""
import json,pathlib,hashlib,urllib.request,concurrent.futures
D=pathlib.Path(__file__).resolve().parent
rows=json.loads((D/'source-manifest.json').read_text())
def fetch(row):
 assert row['url'].startswith('https://raw.githubusercontent.com/')
 target=D/'source'/row['path'];assert target.resolve().is_relative_to((D/'source').resolve())
 with urllib.request.urlopen(row['url'],timeout=45)as f:body=f.read()
 assert hashlib.sha256(body).hexdigest()==row['sha256'],row['path']
 target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(body)
 return row['path']
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:
 for path in pool.map(fetch,rows):print(path)
