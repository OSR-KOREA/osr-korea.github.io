"""Read-only public activity snapshot, integrity verification and restore impact review.

Only the public activity JSON is included. No private data, CMS backup, credentials,
automatic restore, GitHub write or deployment. Keep snapshots outside the repository.
"""
import argparse
import base64
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import runpy

ROOT=Path(__file__).resolve().parent.parent
SOURCE=ROOT/"events/activity-records.json"
qa=runpy.run_path(str(Path(__file__).with_name("qa-activity-data.py")))
aggregate,require,FIELDS=(qa[k] for k in ("aggregate","require","FIELDS"))
FORMAT="osr-public-activity-snapshot-v1"
TOP={"sourceDate","records","themes","themeMethod"}

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def parse(raw):
    def unique(pairs):
        result={}
        for k,v in pairs:
            require(k not in result,"Duplicate JSON key")
            result[k]=v
        return result
    return json.loads(raw,object_pairs_hook=unique)

def check_data(raw):
    payload=parse(raw)
    require(isinstance(payload,dict) and set(payload)==TOP,"Unexpected public data fields")
    require(all(isinstance(t,dict) and set(t)=={"id","label","description"} for t in payload["themes"]),"Unexpected theme fields")
    return payload,aggregate(payload)

def snapshot(raw):
    _,summary=check_data(raw)
    return {"format":FORMAT,"createdAt":datetime.now(timezone.utc).isoformat(),
            "sourceSha256":sha(raw),"sourceDate":summary["sourceDate"],
            "payloadBase64":base64.b64encode(raw).decode("ascii")}

def verify(package):
    require(isinstance(package,dict) and set(package)=={"format","createdAt","sourceSha256","sourceDate","payloadBase64"},"Snapshot structure")
    require(package["format"]==FORMAT,"Unsupported snapshot format")
    raw=base64.b64decode(package["payloadBase64"],validate=True)
    require(sha(raw)==package["sourceSha256"],"Snapshot hash mismatch")
    data,summary=check_data(raw)
    require(summary["sourceDate"]==package["sourceDate"],"Snapshot date mismatch")
    return raw,data,summary

def compare(current_raw,package):
    current,before=check_data(current_raw)
    raw,old,after=verify(package)
    a={r["id"]:r for r in current["records"]}
    b={r["id"]:r for r in old["records"]}
    common=a.keys()&b.keys()
    changes=[{"id":key,"fields":sorted(k for k in FIELDS if a[key][k]!=b[key][k])}
             for key in sorted(common) if a[key]!=b[key]]
    return {"status":"restore impact review only; not approved or applied",
            "currentSha256":sha(current_raw),"snapshotSha256":sha(raw),
            "sameBytes":current_raw==raw,"currentSourceDate":before["sourceDate"],
            "snapshotSourceDate":after["sourceDate"],
            "wouldAddIds":sorted(b.keys()-a.keys()),
            "wouldRemoveIds":sorted(a.keys()-b.keys()),
            "wouldUpdate":changes,
            "taxonomyChanged":current["themes"]!=old["themes"] or current["themeMethod"]!=old["themeMethod"],
            "before":before["total"],"after":after["total"],
            "delta":{k:after["total"][k]-before["total"][k] for k in before["total"]},
            "annualBefore":before["annual"],"annualAfter":after["annual"],
            "themesBefore":before["themes"],"themesAfter":after["themes"],
            "reviewWarnings":["A hash checks integrity, not provenance or approval.",
                              "Reconfirm all records to be restored, especially previously removed records.",
                              "Older source dates and historical cards require separate review.",
                              "Regenerate and verify pages on a reviewed branch; never force-push."]}

def outside(path):
    p=Path(path).resolve()
    require(not p.is_relative_to(ROOT),"Keep snapshot outside public repository")
    return p

def write_new(path,package):
    p=outside(path)
    require(p.suffix.lower()==".json","Snapshot must be a JSON file")
    with p.open("x",encoding="utf-8") as f:
        json.dump(package,f,ensure_ascii=False,indent=2)
        f.write("\n")

def self_test(raw):
    original,_=check_data(raw)
    package=snapshot(raw)
    require(verify(package)[0]==raw,"Exact-byte round trip failed")
    same=compare(raw,package)
    require(same["sameBytes"] and not same["wouldAddIds"] and not same["wouldRemoveIds"] and not same["wouldUpdate"],"Identical snapshot mismatch")
    edited=deepcopy(original)
    first=next(r for r in edited["records"] if r["people"] is not None)
    first["people"]+=1
    dropped=next(r for r in edited["records"] if r["id"]!=first["id"])
    edited["records"].remove(dropped)
    added={**first,"id":f"{first['year']}-999999997","people":None}
    edited["records"].append(added)
    changed_raw=json.dumps(edited,ensure_ascii=False).encode("utf-8")
    diff=compare(changed_raw,package)
    require(diff["wouldAddIds"]==[dropped["id"]] and diff["wouldRemoveIds"]==[added["id"]] and diff["wouldUpdate"]==[{"id":first["id"],"fields":["people"]}],"Restore diff mismatch")
    invalid=[{**package,"sourceSha256":"0"*64},{**package,"sourceDate":"2000-01-01"},
             {**package,"format":"unknown"},{**package,"payloadBase64":"invalid!"},
             {**package,"unapprovedField":"QA"}]
    for p in invalid:
        try: verify(p)
        except (ValueError,TypeError,KeyError): pass
        else: raise ValueError("Invalid snapshot accepted")
    require(check_data(raw)[0]==original,"Source modified")
    return {"status":"PASS","positive_cases":3,"negative_cases":len(invalid)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--snapshot",type=Path,help="Create a new external snapshot JSON")
    modes.add_argument("--verify",type=Path,help="Verify external snapshot without restoring")
    modes.add_argument("--compare",type=Path,help="Preview restore impact against current public JSON")
    modes.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    raw=SOURCE.read_bytes()
    if args.self_test:
        result=self_test(raw)
    elif args.snapshot:
        package=snapshot(raw)
        require(SOURCE.read_bytes()==raw,"Source changed during backup")
        write_new(args.snapshot,package)
        result={"status":"snapshot created","sourceSha256":package["sourceSha256"],"sourceDate":package["sourceDate"]}
    else:
        package=parse(outside(args.verify or args.compare).read_bytes())
        if args.compare: result=compare(raw,package)
        else:
            _,_,summary=verify(package)
            result={"status":"integrity verified, not approval","sourceSha256":package["sourceSha256"],**summary}
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
