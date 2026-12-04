"""Generate or verify homepage CSS bundle without changing cascade order."""
from pathlib import Path
import argparse,re
root=Path(__file__).resolve().parent.parent
paths=["site.css","site-common.css","site-final.css","cms/cms.css","portal/portal.css","assets/photos.css"]
p=argparse.ArgumentParser();p.add_argument("--fix",action="store_true");args=p.parse_args()
bundle="/* Generated homepage bundle; source order preserved. */\n"
for path in paths:
    source=(root/path).read_text(encoding="utf-8")
    if re.search(r"@import\b|@charset\b|url\s*\(",source,re.I):
        raise SystemExit("Review CSS imports or URL resolution before bundling: "+path)
    bundle+="\n/* "+path+" */\n"+source+"\n"
target=root/"assets/home-bundle.css"
if args.fix: target.write_text(bundle,encoding="utf-8")
elif target.read_text(encoding="utf-8")!=bundle: raise SystemExit("Homepage bundle stale; run python tools/qa-home-css.py --fix")
print("Homepage CSS bundle matches all six source stylesheets")
