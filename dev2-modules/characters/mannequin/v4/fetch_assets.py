"""Download only pinned, hash-checked CC0 assets. No upstream executable sources."""
import argparse, hashlib, json, time, urllib.request, concurrent.futures
from pathlib import Path
def fetch(x,dest):
    p=dest/x['path'];p.parent.mkdir(parents=True,exist_ok=True)
    def valid(b):return hashlib.sha256(b).hexdigest()==x['sha256'] and hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()==x['gitsha']
    if p.exists():
        if valid(p.read_bytes()):return
        raise ValueError('Existing asset does not match lock: '+str(p))
    url=f"https://raw.githubusercontent.com/{x['repo']}/{x['ref']}/{x['source']}"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url,timeout=45) as r:b=r.read()
            if not valid(b):raise ValueError('Asset hash mismatch: '+x['path'])
            p.write_bytes(b);return
        except (OSError,TimeoutError):
            if attempt==2:raise
            time.sleep(2**attempt)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',required=True);opts=a.parse_args();xs=json.loads(Path(__file__).with_name('assets.lock.json').read_text())
    with concurrent.futures.ThreadPoolExecutor(8) as pool:list(pool.map(lambda x:fetch(x,Path(opts.out)),xs))
    print('Verified locked CC0 assets:',len(xs))
