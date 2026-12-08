"""Preview or explicitly apply numeric HTML refresh for the reviewed 2019–2026 batch.
No publication, network, source-data edits, or changes to original reference statistics.
Run python tools/refresh-activity-pages.py [--write].
"""
import argparse
import json
import re
import runpy
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
qa = runpy.run_path(str(Path(__file__).with_name("qa-activity-data.py")))
aggregate, verify_pages, require, PAGES = (qa[k] for k in ("aggregate","verify_pages","require","PAGES"))
NUM = r"[\d,]+"

def refresh(payload, pages):
    summary = aggregate(payload)
    total, annual, themes = summary["total"], summary["annual"], summary["themes"]
    # New years, source batches and topic taxonomy require explicit editorial review.
    require(list(annual)==list(range(2019,2027)) and summary["sourceDate"]=="2026-12-06", "New year or source batch: review dates, year options, history examples and reference totals before extending generator")
    require(list(themes)==["disaster","mountain","nature","firstaid","leader","mixed"], "New taxonomy requires editorial review")
    fmt=lambda n:f"{n:,}"
    count, people, missing=(fmt(total[k]) for k in ("count","people","missing"))
    def sub(s, pattern, value, expected):
        out,n=re.subn(pattern,lambda m: value(m) if callable(value) else value,s)
        require(n==expected, f"Unexpected HTML template match: {pattern} ({n}, expected {expected})")
        return out
    result={}
    for path in PAGES:
        s=pages[path]
        if path in PAGES[:3]:
            for label,value in (("공개 교육·행사 기록",count),("기록상 누적 인원",people),("2026년 공개 기록",fmt(annual[2026]["count"]))):
                s=sub(s,rf"(<span>{label}</span><strong>){NUM}(<span class=\"osr-action-unit\">)",lambda m:m[1]+value+m[2],1)
            s=sub(s,rf"<small>{NUM}명 · 12\.06\. 기준</small>",f"<small>{fmt(annual[2026]['people'])}명 · 12.06. 기준</small>",1)
            for metric,step in (("people",1000),("count",20),("theme-people",1000),("theme-count",100)):
                key=metric.removeprefix("theme-")
                topic=metric.startswith("theme-")
                buckets=themes if topic else annual
                pattern=rf'(<div class="osr-action-series[^"]*" data-series="{metric}"(?: data-maximum="\d+")?>.*?</ul>)'
                def panel(m):
                    block=m[1]
                    scale=re.search(r"0~([\d,]+)",block)
                    require(scale is not None,"Missing chart scale")
                    maximum=max(int(scale[1].replace(",","")),step*((max(v[key] for v in buckets.values())+step-1)//step))
                    block=sub(block,r"0~"+NUM,"0~"+fmt(maximum),1)
                    if topic: block=sub(block,r'data-maximum="\d+"',f'data-maximum="{maximum}"',1)
                    for identifier,bucket in buckets.items():
                        field="theme" if topic else "year"
                        css="osr-topic-number" if topic else "osr-action-number"
                        unit="명" if key=="people" else "개"
                        n=bucket[key]
                        bar_pattern=rf'(<a [^>]*data-{field}="{identifier}" data-value=")\d+("[^>]*?style="--ratio:)[\d.]+(%\" aria-label="[^"]*? ){NUM}({unit},[^"]*"[^>]*>.*?class="{css}">){NUM}(</(?:span|strong)>)'
                        block=sub(block,bar_pattern,lambda a:a[1]+str(n)+a[2]+f"{100*n/maximum:.6f}"+a[3]+fmt(n)+a[4]+fmt(n)+a[5],1)
                    return block
                s=sub(s,pattern,panel,1)
            s=sub(s,rf"인원 미기재 {NUM}개는 인원 합계",f"인원 미기재 {missing}개는 인원 합계",2)
            s=sub(s,rf"공개 목록 {NUM}개 기준이며",f"공개 목록 {count}개 기준이며",1)
            s=sub(s,rf"인원 수치가 없는 {NUM}개 기록은",f"인원 수치가 없는 {missing}개 기록은",1)
        if path in ("events/index.html","history/index.html"):
            prefix="공개 목록" if path.startswith("events/") else "공개 기록"
            for year,bucket in annual.items():
                locator=f'id="education-{year}"' if path.startswith("events/") else f'data-education-year="{year}"'
                s=sub(s,rf'({locator}>[^<]*<h[35]>.*?<strong>){prefix} {NUM}개 · {NUM}명',lambda m:m[1]+f"{prefix} {fmt(bucket['count'])}개 · {fmt(bucket['people'])}명",1)
            s=sub(s,rf"인원 수치가 없는 기록 {NUM}개",f"인원 수치가 없는 기록 {missing}개",1)
        if path=="index.html":
            s=sub(s,rf"공개 교육·행사 기록 {NUM}개 · 기록 인원 {NUM}명",f"공개 교육·행사 기록 {count}개 · 기록 인원 {people}명",1)
        elif path=="events/index.html":
            s=sub(s,rf"공개 실적 목록:</strong> {NUM}개 기록 · 인원 기재값 {NUM}명",f"공개 실적 목록:</strong> {count}개 기록 · 인원 기재값 {people}명",1)
            s=sub(s,rf"2019~2026년 교육·행사 기록 {NUM}개를",f"2019~2026년 교육·행사 기록 {count}개를",1)
            s=sub(s,rf"공개 목록의 인원 기재값 합계 {NUM}명",f"공개 목록의 인원 기재값 합계 {people}명",1)
        elif path=="about/index.html":
            s=sub(s,rf"교육·행사 기록 {NUM}개\(인원 기재값 {NUM}명\)",f"교육·행사 기록 {count}개(인원 기재값 {people}명)",1)
        elif path=="fields/education/index.html":
            s=sub(s,rf"공개 교육·행사 기록 {NUM}개를",f"공개 교육·행사 기록 {count}개를",1)
        result[path]=s
    errors=verify_pages(summary,result)
    require(not errors,"Generated HTML rejected: "+"; ".join(errors))
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true",help="Write the five validated local HTML files; does not commit or publish")
    args=parser.parse_args()
    payload=json.loads((ROOT/"events/activity-records.json").read_text(encoding="utf-8"))
    pages={p:(ROOT/p).read_text(encoding="utf-8") for p in PAGES}
    result=refresh(payload,pages)
    require(refresh(payload,result)==result,"Refresh not idempotent")
    # A local in-memory fixture exercises numeric corrections; never write fixture data.
    trial=deepcopy(payload)
    row=next(r for r in trial["records"] if r["people"] is not None)
    row["people"]+=1
    updated=refresh(trial,result)
    require(updated!=result and not verify_pages(aggregate(trial),updated),"Numeric change contract failed")
    changed=[p for p in PAGES if result[p]!=pages[p]]
    if args.write:
        for p in changed: (ROOT/p).write_text(result[p],encoding="utf-8")
    print(json.dumps({"mode":"write" if args.write else "preview","changed":changed,"summary":aggregate(payload)},ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
