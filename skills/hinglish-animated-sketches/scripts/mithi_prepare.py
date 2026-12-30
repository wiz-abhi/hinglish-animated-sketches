"""Explicit opt-in preparation for Mithi. Network is never used during synthesis."""
import argparse, gzip, hashlib, json, os, tempfile, urllib.request
from pathlib import Path

MANIFEST=Path(__file__).resolve().parents[1]/'assets'/'mithi-edge-stock.manifest.json'
def snapshot(target,fetch=False,verify=False):
    data=json.loads(MANIFEST.read_text());rows=data['assets']
    total=sum(r['download_bytes'] for r in rows);installed=sum(r['installed_bytes'] for r in rows)
    if total>100_000_000:raise ValueError("small model download budget exceeded")
    if not (fetch or verify):return total,installed
    for r in rows:
        out=target/r['file']
        if out.is_file() and out.stat().st_size==r['installed_bytes'] and hashlib.sha256(out.read_bytes()).hexdigest()==r['sha256']:continue
        if out.exists():raise ValueError(f"{out.name}: existing file differs; refusing overwrite")
        if not fetch:raise ValueError(f"missing {out.name}; run mithi_prepare.py --download first")
        target.mkdir(parents=True,exist_ok=True)
        try:
            with urllib.request.urlopen(r['url'], timeout=60) as response:raw=response.read(r['download_bytes']+1)
        except OSError as exc:raise ValueError(f"download failed: {out.name}: {exc}") from exc
        if len(raw)!=r['download_bytes']:raise ValueError(f"download size mismatch: {out.name}")
        payload=gzip.decompress(raw) if r['compressed'] else raw
        if len(payload)!=r['installed_bytes'] or hashlib.sha256(payload).hexdigest()!=r['sha256']:
            raise ValueError(f"hash/size mismatch: {out.name}")
        with tempfile.NamedTemporaryFile(dir=target,delete=False) as f:
            f.write(payload);tmp=Path(f.name)
        try:
            # Atomic no-clobber: a concurrent installer cannot replace an existing file.
            os.link(tmp,out)
        finally:tmp.unlink(missing_ok=True)
    return total,installed
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);g=p.add_mutually_exclusive_group();g.add_argument('--download',action='store_true');g.add_argument('--verify',action='store_true');a=p.parse_args()
    size,installed=snapshot(a.directory,a.download,a.verify)
    print(f'{size:,} bytes download; {installed:,} bytes installed; '+('assets verified' if a.verify or a.download else 'dry run; nothing downloaded'))
