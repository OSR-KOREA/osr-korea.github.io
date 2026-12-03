"""Read-only, redacted heuristic scan of reachable Git text blobs. Not a security audit."""
import collections, re, subprocess, sys
from pathlib import Path
PATTERNS={
    "private-key": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "github-token": re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b"),
    "aws-access-key": re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "google-api-key": re.compile(rb"\bAIza[0-9A-Za-z_-]{35}\b"),
    "jwt-shaped": re.compile(rb"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{15,}\b"),
}
def scan(path):
    def git(*args,**kw):return subprocess.check_output(["git","-C",str(path),*args],**kw)
    objects=git("rev-list","--objects","--all").splitlines()
    ids=list(dict.fromkeys(line.split(b" ",1)[0] for line in objects))
    meta=git("cat-file","--batch-check=%(objectname) %(objecttype) %(objectsize)",input=b"\n".join(ids)+b"\n").splitlines()
    hits=collections.Counter(); scanned=0; skipped=0
    for line in meta:
        sha,kind,size=line.split()
        if kind!=b"blob":continue
        if int(size)>5*1024*1024:skipped+=1;continue
        data=git("cat-file","blob",sha.decode())
        if b"\x00" in data:skipped+=1;continue
        scanned+=1
        for name,pat in PATTERNS.items():
            if pat.search(data):hits[name]+=1
    print(f"{path.name}: unique text blobs={scanned}, binary/large skipped={skipped}, pattern matches by type={dict(hits)}")
    return bool(hits)
if __name__=="__main__":
    failed=[scan(Path(p).resolve()) for p in sys.argv[1:] or ["."]]
    # No candidate values, paths or object IDs are emitted to public logs.
    raise SystemExit(any(failed))
