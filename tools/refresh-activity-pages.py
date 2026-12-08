"""Preview or explicitly apply reviewed public activity HTML refresh.
No publication, network, source-data edits, or changes to original reference statistics.
Run python tools/refresh-activity-pages.py [--write --reviewed-source-date YYYY-MM-DD].
"""
import argparse
import json
import re
import runpy
from copy import deepcopy
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
qa = runpy.run_path(str(Path(__file__).with_name("qa-activity-data.py")))
aggregate, verify_pages, require, PAGES = (qa[k] for k in ("aggregate","verify_pages","require","PAGES"))
NUM = r"[\d,]+"
BASE_YEARS = list(range(2019,2027))
BASE_DATE = "2026-12-06"
START = "<!-- osr-extra-years:start -->"
END = "<!-- osr-extra-years:end -->"

def refresh(payload, pages):
    summary = aggregate(payload)
    total, annual, themes = summary["total"], summary["annual"], summary["themes"]
    years = list(annual)
    require(years[:8]==BASE_YEARS, "Historical year coverage changed; review original year cards")
    require(summary["sourceDate"]>=BASE_DATE, "Source date predates original public batch")
    require(list(themes)==["disaster","mountain","nature","firstaid","leader","mixed"], "New taxonomy requires editorial review")
    latest, stamp = years[-1], date.fromisoformat(summary["sourceDate"])
    fmt=lambda n:f"{n:,}"
    count, people, missing=(fmt(total[k]) for k in ("count","people","missing"))
    period=f"{years[0]}~{latest}"
    baseline=years==BASE_YEARS and summary["sourceDate"]==BASE_DATE
    def sub(s, pattern, value, expected):
        out,n=re.subn(pattern,lambda m: value(m) if callable(value) else value,s)
        require(n==expected, f"Unexpected HTML template match: {pattern} ({n}, expected {expected})")
        return out
    def remove_generated(s):
        require(s.count(START)==s.count(END) and s.count(START)<=1,"Malformed generated-year markers")
        return re.sub(re.escape(START)+r".*?"+re.escape(END),"",s,flags=re.S)
    def new_card(year,path):
        bucket=annual[year]
        totals=f"{fmt(bucket['count'])}개 · {fmt(bucket['people'])}명"
        note="공개 기록을 기준으로 집계한 연도별 현황입니다. 대표 활동은 별도 검토 후 추가합니다."
        href=f"/events/?year={year}#activity-posts"
        if path=="events/index.html":
            return f'<article class="activity-theme activity-source-card" id="education-{year}"><h3>{year}년</h3><p>{note}</p><p><strong>공개 목록 {totals}</strong></p><a href="{href}">해당 연도 실적 조회 →</a></article>'
        return f'<article class="osr-info-card" data-education-year="{year}"><h5>{year}년</h5><p>{note}</p><p><strong>공개 기록 {totals}</strong></p><a class="osr-annual-list" href="{href}">해당 연도 실적 전체 조회 →</a></article>'
    result={}
    for path in PAGES:
        s=remove_generated(pages[path])
        if path in PAGES[:3]:
            s=sub(s,rf'(<span>공개 기록 기간</span><strong>)\d+(<span class="osr-action-unit">년</span></strong><small>)\d{{4}}–\d{{4}}(</small>)',lambda m:m[1]+str(len(years))+m[2]+f"{years[0]}–{latest}"+m[3],1)
            for label,value in (("공개 교육·행사 기록",count),("기록상 누적 인원",people)):
                s=sub(s,rf'(<span>{label}</span><strong>){NUM}(<span class="osr-action-unit">)',lambda m:m[1]+value+m[2],1)
            s=sub(s,rf'<span>\d{{4}}년 공개 기록</span><strong>{NUM}(<span class="osr-action-unit">개</span></strong><small>){NUM}명 · \d{{2}}\.\d{{2}}\. 기준</small>',lambda m:f'<span>{latest}년 공개 기록</span><strong>{fmt(annual[latest]["count"])}'+m[1]+f'{fmt(annual[latest]["people"])}명 · {stamp:%m.%d.} 기준</small>',1)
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
                    if not topic:
                        unit="명" if key=="people" else "개"
                        label="기록상 인원" if key=="people" else "공개 활동 기록 수"
                        cls="osr-action-bars"+(" osr-action-bars-extended" if len(years)>8 else "")
                        bars=[]
                        for y,v in annual.items():
                            n=v[key]
                            highlight=" osr-action-latest" if y==latest else ""
                            suffix="*" if y==latest else ""
                            bars.append(f'<li><a class="osr-action-year{highlight}" data-year="{y}" data-value="{n}" href="/events/?year={y}#activity-posts" style="--ratio:{100*n/maximum:.6f}%" aria-label="{y}년 {label} {fmt(n)}{unit}, 해당 연도 실적 조회"><span class="osr-action-number">{fmt(n)}</span><span class="osr-action-track" aria-hidden="true"><span class="osr-action-fill"></span></span><span class="osr-action-year-label">{y}{suffix}</span></a></li>')
                        return sub(block,r'<ul class="osr-action-bars(?: osr-action-bars-extended)?" aria-label="[^"]*">.*?</ul>',f'<ul class="{cls}" aria-label="{label}">'+''.join(bars)+'</ul>',1)
                    block=sub(block,r'data-maximum="\d+"',f'data-maximum="{maximum}"',1)
                    for identifier,bucket in buckets.items():
                        unit="명" if key=="people" else "개"
                        n=bucket[key]
                        bar_pattern=rf'(<a [^>]*data-theme="{identifier}" data-value=")\d+("[^>]*?style="--ratio:)[\d.]+(%\" aria-label="[^"]*? ){NUM}({unit},[^"]*"[^>]*>.*?class="osr-topic-number">){NUM}(</strong>)'
                        block=sub(block,bar_pattern,lambda a:a[1]+str(n)+a[2]+f"{100*n/maximum:.6f}"+a[3]+fmt(n)+a[4]+fmt(n)+a[5],1)
                    return block
                s=sub(s,pattern,panel,1)
            scope=("*2026년은 12월 6일 제공 자료 기준입니다." if baseline else f"*최신 공개 기록 연도 {latest}년, 공개 정제 자료 {stamp:%Y.%m.%d.} 기준입니다. 연간 확정 수치가 아닙니다.")
            s=sub(s,r'\*2026년은 12월 6일 제공 자료 기준입니다\.|\*최신 공개 기록 연도 \d{4}년, 공개 정제 자료 \d{4}\.\d{2}\.\d{2}\. 기준입니다\. 연간 확정 수치가 아닙니다\.',scope,1)
            s=sub(s,rf"인원 미기재 {NUM}개는 인원 합계",f"인원 미기재 {missing}개는 인원 합계",2)
            s=sub(s,rf"공개 목록 {NUM}개 기준이며",f"공개 목록 {count}개 기준이며",1)
            s=sub(s,rf"인원 수치가 없는 {NUM}개 기록은",f"인원 수치가 없는 {missing}개 기록은",1)
        if path in ("events/index.html","history/index.html"):
            prefix="공개 목록" if path.startswith("events/") else "공개 기록"
            for year in BASE_YEARS:
                bucket=annual[year]
                locator=f'id="education-{year}"' if path.startswith("events/") else f'data-education-year="{year}"'
                s=sub(s,rf'({locator}>[^<]*<h[35]>.*?<strong>){prefix} {NUM}개 · {NUM}명',lambda m:m[1]+f"{prefix} {fmt(bucket['count'])}개 · {fmt(bucket['people'])}명",1)
            s=sub(s,rf"인원 수치가 없는 기록 {NUM}개",f"인원 수치가 없는 기록 {missing}개",1)
            extra=[y for y in years if y>2026]
            if extra:
                if path.startswith("events/"):
                    marker='<div class="activity-source-grid"><article class="activity-theme activity-source-card" id="education-2026">'
                    generated=START+''.join(new_card(y,path) for y in reversed(extra))+END
                    s=sub(s,re.escape(marker),'<div class="activity-source-grid">'+generated+'<article class="activity-theme activity-source-card" id="education-2026">',1)
                else:
                    marker='</div></section><section id="expert-history"'
                    generated=START+'<section class="osr-info-block" id="additional-education-years" aria-labelledby="additional-education-title"><h3 id="additional-education-title">2027년 이후 공개 교육·행사 기록</h3><p class="osr-note">확인된 공개 목록의 연도별 집계입니다. 조직 연혁 및 개인 전문활동과 구분합니다.</p><div class="osr-info-grid">'+''.join(new_card(y,path) for y in extra)+'</div></section>'+END
                    s=sub(s,re.escape(marker),'</div>'+generated+'</section><section id="expert-history"',1)
        if path=="index.html":
            s=sub(s,rf"\d{{4}}~\d{{4}}년 교육·훈련·활동 기록",f"{period}년 교육·훈련·활동 기록",1)
            s=sub(s,rf"\d{{4}}~\d{{4}}년 공개 교육·행사 기록 {NUM}개 · 기록 인원 {NUM}명",f"{period}년 공개 교육·행사 기록 {count}개 · 기록 인원 {people}명",1)
        elif path=="events/index.html":
            s=sub(s,rf"공개 실적 목록:</strong> {NUM}개 기록 · 인원 기재값 {NUM}명",f"공개 실적 목록:</strong> {count}개 기록 · 인원 기재값 {people}명",1)
            s=sub(s,rf"\d{{4}}~\d{{4}}년 교육·행사 기록 {NUM}개를",f"{period}년 교육·행사 기록 {count}개를",1)
            s=sub(s,rf"공개 목록의 인원 기재값 합계 {NUM}명",f"공개 목록의 인원 기재값 합계 {people}명",1)
            # The excluded 95 and the reference chart belong only to the original batch.
            if not baseline:
                s=sub(s,r"제공 자료\(2026\.12\.06\.\) 중 내부 회의·행정·내용 미기재 등 95개 기록을 제외했습니다\.|최초 제공 자료\(2026\.12\.06\.\)의 공개 선별에서 95개 기록을 제외했습니다\. 공개 정제 자료 기준일은 \d{4}\.\d{2}\.\d{2}\.입니다\.",f"최초 제공 자료(2026.12.06.)의 공개 선별에서 95개 기록을 제외했습니다. 공개 정제 자료 기준일은 {stamp:%Y.%m.%d.}입니다.",1)
        elif path=="history/index.html":
            note="제공 교육 결과 자료(2026.12.06.)에서 선별한 공개 기록입니다." if baseline else f"공개 정제 자료({stamp:%Y.%m.%d.})에 등록된 교육·행사 기록입니다."
            s=sub(s,r"제공 교육 결과 자료\(2026\.12\.06\.\)에서 선별한 공개 기록입니다\.|공개 정제 자료\(\d{4}\.\d{2}\.\d{2}\.\)에 등록된 교육·행사 기록입니다\.",note,1)
        elif path=="about/index.html":
            s=sub(s,r"\d{4}~\d{4}년 제공 자료에 따른 현장 활동의 흐름",f"{period}년 제공 자료에 따른 현장 활동의 흐름",1)
            s=sub(s,rf"교육·행사 기록 {NUM}개\(인원 기재값 {NUM}명\)",f"교육·행사 기록 {count}개(인원 기재값 {people}명)",1)
        elif path=="fields/education/index.html":
            s=sub(s,r"\d{4}~\d{4}년 제공 자료에서",f"{period}년 제공 자료에서",1)
            s=sub(s,rf"공개 교육·행사 기록 {NUM}개를",f"공개 교육·행사 기록 {count}개를",1)
        result[path]=s
    errors=verify_pages(summary,result)
    require(not errors,"Generated HTML rejected: "+"; ".join(errors))
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true",help="Write validated local HTML files; does not commit or publish")
    parser.add_argument("--reviewed-source-date",help="Required with --write for an updated source batch; date must match reviewed JSON")
    args=parser.parse_args()
    payload=json.loads((ROOT/"events/activity-records.json").read_text(encoding="utf-8"))
    pages={p:(ROOT/p).read_text(encoding="utf-8") for p in PAGES}
    if args.write and payload["sourceDate"]!=BASE_DATE:
        require(args.reviewed_source_date==payload["sourceDate"], "Explicit reviewed source date required for new batch")
    result=refresh(payload,pages)
    require(refresh(payload,result)==result,"Refresh not idempotent")
    trial=deepcopy(payload)
    row=next(r for r in trial["records"] if r["people"] is not None)
    row["people"]+=1
    updated=refresh(trial,result)
    require(updated!=result and not verify_pages(aggregate(trial),updated),"Numeric change contract failed")
    future=deepcopy(payload)
    next_year=max(max(r["year"] for r in future["records"]),date.fromisoformat(future["sourceDate"]).year)+1
    future["sourceDate"]=f"{next_year}-01-02"
    future["records"].append({"id":f"{next_year}-999999999","year":next_year,"period":"01.02.","institution":"QA fixture","title":"QA fixture","people":12345,"theme":"disaster"})
    extended=refresh(future,result)
    require(refresh(future,extended)==extended,"New-year refresh not idempotent")
    require(not verify_pages(aggregate(future),extended),"New-year display contract failed")
    require(extended["history/index.html"].count('data-education-year=')==len(aggregate(future)["annual"]),"New year history coverage")
    # Do not change the historical reference chart, personal history or the 16 original examples.
    ref=lambda s:s[s.index('<section id="education-records"'):s.index('</figure>',s.index('<section id="education-records"'))]
    require(ref(extended["events/index.html"])==ref(result["events/index.html"]),"Original reference statistics changed")
    require(extended["history/index.html"].count('class="osr-annual-examples"')==result["history/index.html"].count('class="osr-annual-examples"'),"Historical examples changed")
    require("QA fixture" not in ''.join(extended.values()),"Fixture detail unexpectedly published")
    changed=[p for p in PAGES if result[p]!=pages[p]]
    if args.write:
        for p in changed: (ROOT/p).write_text(result[p],encoding="utf-8")
    print(json.dumps({"mode":"write" if args.write else "preview","changed":changed,"new_year_fixture":"PASS","summary":aggregate(payload)},ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
