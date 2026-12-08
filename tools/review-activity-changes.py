"""Prepare a reviewed public activity change candidate, without editing or publishing the site.

Default: preview only. --output must be a new JSON file outside this repository.
Only already-reviewed, public-safe record fields belong in the change input.
Never put source spreadsheets, names of participants, private contact details or review evidence here.
"""
import argparse
from copy import deepcopy
from datetime import date
import hashlib
import json
from pathlib import Path
import runpy

ROOT=Path(__file__).resolve().parent.parent
SOURCE=ROOT/"events/activity-records.json"
qa=runpy.run_path(str(Path(__file__).with_name("qa-activity-data.py")))
aggregate, require, FIELDS, PAGES=(qa[k] for k in ("aggregate","require","FIELDS","PAGES"))
refresh=runpy.run_path(str(Path(__file__).with_name("refresh-activity-pages.py")))["refresh"]

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def parse(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:
            require(k not in d,"Duplicate JSON key")
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=unique)

def prepare(raw,manifest,pages):
    base=parse(raw)
    before=aggregate(base)
    require(isinstance(manifest,dict) and set(manifest)=={"baseSha256","sourceDate","changes"}, "Unexpected change manifest fields")
    require(manifest["baseSha256"]==digest(raw),"Source fingerprint changed; obtain fresh preview and review")
    new_date=date.fromisoformat(manifest["sourceDate"])
    require(new_date.isoformat()==manifest["sourceDate"] and new_date>=date.fromisoformat(base["sourceDate"]), "Invalid or backwards source date")
    changes=manifest["changes"]
    require(isinstance(changes,list) and 0<len(changes)<=1000,"Expected 1–1000 reviewed changes")
    rows={row["id"]:deepcopy(row) for row in base["records"]}
    touched=set()
    added=[]
    review=[]
    for n,change in enumerate(changes,1):
        require(isinstance(change,dict),"Invalid change")
        op=change.get("op")
        require(op in ("add","update","remove"),f"Change {n}: invalid operation")
        require(set(change)==({"op","id","record"} if op!="remove" else {"op","id"}),f"Change {n}: unexpected fields")
        key=change["id"]
        require(isinstance(key,str) and key not in touched,f"Change {n}: duplicate or invalid target")
        touched.add(key)
        require((key not in rows) if op=="add" else (key in rows),f"Change {n}: target existence conflict")
        if op=="remove":
            del rows[key]
        else:
            row=change["record"]
            require(isinstance(row,dict) and set(row)==FIELDS and row["id"]==key,f"Change {n}: invalid public record fields")
            if op=="update":
                require(row["year"]==rows[key]["year"],f"Change {n}: year/ID change requires separate review")
                require(row!=rows[key],f"Change {n}: no actual change")
            else:
                added.append(key)
            rows[key]=deepcopy(row)
        review.append({"op":op,"id":key})
    candidate=deepcopy(base)
    candidate["sourceDate"]=manifest["sourceDate"]
    # New records appear first within their year; retain existing within-year ordering.
    order=added+[row["id"] for row in base["records"] if row["id"] in rows]
    candidate["records"]=sorted((rows[key] for key in order),key=lambda row:row["year"],reverse=True)
    after=aggregate(candidate)
    rendered=refresh(candidate,pages)
    require(refresh(candidate,rendered)==rendered,"Candidate HTML not idempotent")
    changed_pages=[p for p in PAGES if pages[p]!=rendered[p]]
    return candidate,{"baseSha256":digest(raw),"sourceDate":manifest["sourceDate"],"operations":review,
                      "before":before["total"],"after":after["total"],
                      "delta":{k:after["total"][k]-before["total"][k] for k in before["total"]},
                      "changedPages":changed_pages,
                      "annual":after["annual"],"themes":after["themes"],
                      "status":"validated candidate, not approved or published"}

def self_test(raw,pages):
    data=parse(raw)
    first=next(row for row in data["records"] if row["people"] is not None)
    new=deepcopy(first)
    new["id"]=f"{first['year']}-999999998"
    new["people"]=None
    updated=deepcopy(first)
    updated["people"]+=1
    other=next(row for row in data["records"] if row["id"]!=first["id"] and row["year"]==first["year"])
    base={"baseSha256":digest(raw),"sourceDate":data["sourceDate"]}
    def manifest(changes): return {**base,"changes":changes}
    add={"op":"add","id":new["id"],"record":new}
    edit={"op":"update","id":first["id"],"record":updated}
    remove={"op":"remove","id":other["id"]}
    candidate,report=prepare(raw,manifest([add,edit,remove]),pages)
    require(report["delta"]=={"count":0,"people":1-(other["people"] or 0),"missing":1-int(other["people"] is None)},"Combined delta mismatch")
    require(not any(row["id"]==other["id"] for row in candidate["records"]),"Removal not applied")
    require(next(row for row in candidate["records"] if row["id"]==new["id"])["people"] is None,"Null handling failed")
    require(parse(raw)==data,"Input changed")
    invalid=[
        {**manifest([add]),"baseSha256":"0"*64},
        {**manifest([add]),"sourceDate":"2000-01-01"},
        manifest([add,add]),
        manifest([{"op":"remove","id":"unknown"}]),
        manifest([{"op":"add","id":first["id"],"record":first}]),
        manifest([{"op":"update","id":first["id"],"record":first}]),
        manifest([{"op":"update","id":first["id"],"record":{**updated,"year":first["year"]+1}}]),
        manifest([{"op":"add","id":new["id"],"record":{**new,"private_field":"QA"}}]),
        manifest([{"op":"add","id":new["id"],"record":{**new,"people":-1}}]),
        manifest([{"op":"add","id":new["id"],"record":{**new,"theme":"unknown"}}]),
        manifest([{"op":"remove","id":other["id"],"private_notes":"QA"}]),
    ]
    for i,item in enumerate(invalid):
        try: prepare(raw,item,pages)
        except (ValueError,TypeError,KeyError): pass
        else: raise ValueError(f"Invalid change accepted: {i+1}")
    return {"status":"PASS","positive_combined_case":1,"negative_cases":len(invalid)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest",type=Path,help="Local reviewed change JSON, kept outside repository")
    parser.add_argument("--output",type=Path,help="New external JSON candidate file; no automatic publication")
    parser.add_argument("--fingerprint",action="store_true",help="Print source SHA-256 and aggregate only")
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    raw=SOURCE.read_bytes()
    pages={p:(ROOT/p).read_text(encoding="utf-8") for p in PAGES}
    if args.self_test or args.fingerprint:
        require(not args.manifest and not args.output,"Choose one operation")
        result=self_test(raw,pages) if args.self_test else {"baseSha256":digest(raw),**aggregate(parse(raw))}
        if args.self_test:
            result["snapshotTests"]=runpy.run_path(str(Path(__file__).with_name("activity-snapshot.py")))["self_test"](raw)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return
    require(args.manifest is not None,"Provide --manifest, --fingerprint, or --self-test")
    require(not args.manifest.resolve().is_relative_to(ROOT),"Keep change manifest outside public repository")
    candidate,report=prepare(raw,parse(args.manifest.read_bytes()),pages)
    if args.output:
        out=args.output.resolve()
        require(not out.is_relative_to(ROOT) and out.suffix.lower()==".json","Candidate must be an external JSON file")
        require(SOURCE.read_bytes()==raw,"Source changed during review; rerun")
        with out.open("x",encoding="utf-8") as handle:
            json.dump(candidate,handle,ensure_ascii=False,indent=2)
            handle.write("\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
