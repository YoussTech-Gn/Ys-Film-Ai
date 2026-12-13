#!/usr/bin/env python3
"""Validate nonempty declared files and optional SHA-256; no writes or cloud calls."""
import argparse, hashlib, json, sys
from pathlib import Path

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def audit(manifest):
    root=manifest.resolve().parent; data=json.loads(manifest.read_text(encoding='utf-8')); rows=data['files']; checks=[]; seen=set()
    if not isinstance(rows,list) or not rows: raise ValueError('Empty or invalid file list')
    for row in rows:
        rel=row['path']; p=(root/rel).resolve(); ok=False; reason=''; size=None
        if Path(rel).is_absolute() or not p.is_relative_to(root) or p==root: reason='Path escapes kit'
        elif p in seen: reason='Duplicate entry'
        elif not p.is_file(): reason='Missing file'
        else:
            size=p.stat().st_size; ok=size>0; reason='Present' if ok else 'Empty file'
            if ok and 'sha256' in row: ok=digest(p).lower()==row['sha256'].lower(); reason='Hash matches' if ok else 'SHA-256 mismatch'
        seen.add(p); checks.append(dict(path=rel,status='PASS' if ok else 'FAIL',reason=reason,bytes=size))
    return checks

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('manifest',type=Path); a=p.parse_args()
    try:
        checks=audit(a.manifest); ok=all(c['status']=='PASS' for c in checks); print(json.dumps({'status':'PASS' if ok else 'FAIL','checks':checks,'scope':'Declared local files only; compare manifest against brief and verify AE/cloud separately'},indent=2)); return 0 if ok else 1
    except Exception as e: print(json.dumps({'status':'UNVERIFIED','error':str(e)})); return 2
if __name__=='__main__': sys.exit(main())
