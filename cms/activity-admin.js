/* Local change-manifest composer. No database write, storage, or publication. */
(()=>{'use strict';
const e=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n};
const fields=['id','year','period','institution','title','people','theme'];
const fmt=n=>Number(n).toLocaleString('ko-KR');
const require=(ok,msg)=>{if(!ok)throw Error(msg)};
function validDate(s){return /^\d{4}-\d{2}-\d{2}$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString().slice(0,10)===s}
function validRow(r,themes,sourceDate){
 require(r&&typeof r==='object'&&Object.keys(r).length===fields.length&&fields.every(k=>Object.hasOwn(r,k)),'공개 기록 필드 오류');
 require(Number.isInteger(r.year)&&r.year>=2000&&r.year<=Number(sourceDate.slice(0,4))&&typeof r.id==='string'&&/^20\d{2}-\d+$/.test(r.id)&&r.id.startsWith(r.year+'-'),'ID 또는 연도 오류');
 require(['period','institution','title'].every(k=>typeof r[k]==='string'&&r[k].trim()),'기간·기관·활동명 필수');
 require(r.people===null||(Number.isSafeInteger(r.people)&&r.people>=0),'인원은 0 이상의 정수 또는 미기재');
 require(themes.has(r.theme),'활동 주제 오류');
}
function totals(rows){return {count:rows.length,people:rows.reduce((s,r)=>s+(r.people??0),0),missing:rows.filter(r=>r.people===null).length}}
async function open({root,back,authorized,btn,say}){
 require(authorized(),'관리자 권한 또는 세션 확인 필요');
 const generation=window.OSRCMS.sessionGeneration();
 const active=()=>authorized()&&window.OSRCMS.sessionGeneration()===generation&&root.contains(panel);
 const res=await fetch('/events/activity-records.json',{cache:'no-store',credentials:'omit'});
 if(!res.ok)throw Error('공개 실적 조회 실패');
 const bytes=await res.arrayBuffer(),base=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
 require(authorized()&&window.OSRCMS.sessionGeneration()===generation,'세션이 변경되었습니다.');
 require(validDate(base.sourceDate)&&Array.isArray(base.records)&&base.records.length&&Array.isArray(base.themes),'공개 실적 자료 오류');
 const themes=new Map(base.themes.map(t=>[t.id,t.label]));
 require(themes.size===base.themes.length,'주제 중복');
 const original=new Map();
 for(const r of base.records){validRow(r,themes,base.sourceDate);require(!original.has(r.id),'실적 ID 중복');original.set(r.id,r)}
 const panel=e('section');panel.id='activity-admin-panel';panel.className='cms-panel';
 const message=e('p');message.setAttribute('role','status');message.id='activity-admin-message';
 const form=e('form');form.className='cms-form';form.id='activity-admin-form';
 const preview=e('section');preview.id='activity-admin-preview';
 const pending=new Map();
 const label=(title,name,type,value='')=>{const l=e('label',title),n=e(type==='select'?'select':'input');n.name=name;if(type!=='select')n.type=type;n.value=value;l.append(n);form.append(l);return n};
 const options=(n,items)=>{n.replaceChildren(...items.map(([v,t])=>new Option(t,v)))};
 const date=label('공개 자료 기준일','sourceDate','date',base.sourceDate);date.required=true;date.min=base.sourceDate;
 const op=label('변경 유형','op','select');options(op,[['add','신규 등록'],['update','기존 실적 수정'],['remove','공개 목록 제외']]);
 const search=label('기존 실적 찾기 (ID·활동명·기관)','search','search');
 const select=label('기존 실적 선택','target','select');
 const inputs={};for(const [name,title,type] of [['id','실적 ID (연도-번호)','text'],['year','연도','number'],['period','일자·기간','text'],['institution','함께한 기관','text'],['title','행사명·활동 내용','text'],['people','기록상 인원 (미기재는 빈칸)','number'],['theme','활동 주제','select']])inputs[name]=label(title,name,type);
 inputs.year.min='2000';inputs.year.max='2099';inputs.year.step='1';inputs.people.min='0';inputs.people.step='1';inputs.id.maxLength=40;inputs.period.maxLength=200;inputs.institution.maxLength=300;inputs.title.maxLength=500;options(inputs.theme,[['','선택'],...themes]);
 function setRow(r){for(const k of fields)inputs[k].value=r?.[k]??''}
 function filter(){const q=search.value.trim().toLowerCase(),current=select.value;const rows=base.records.filter(r=>[r.id,r.title,r.institution].join(' ').toLowerCase().includes(q));options(select,[['','선택'],...rows.map(r=>[r.id,r.id+' · '+r.title+' · '+r.institution])]);if(rows.some(r=>r.id===current))select.value=current}
 function mode(){const adding=op.value==='add',removing=op.value==='remove';search.disabled=adding;select.disabled=adding;for(const k of fields){inputs[k].disabled=removing;inputs[k].readOnly=!adding&&['id','year'].includes(k)}setRow(adding?null:original.get(select.value));message.textContent='';}
 function report(){
  const rows=new Map(original);for(const ch of pending.values()){if(ch.op==='remove')rows.delete(ch.id);else rows.set(ch.id,ch.record)}
  require(rows.size>0,'공개 실적 전체 제외는 별도 검토가 필요합니다.');
  const before=totals([...original.values()]),after=totals([...rows.values()]);
  preview.replaceChildren(e('h3','변경 후보 미리보기'),e('p','기록 '+fmt(before.count)+' → '+fmt(after.count)+'개 · 인원 '+fmt(before.people)+' → '+fmt(after.people)+'명 · 미기재 '+fmt(before.missing)+' → '+fmt(after.missing)+'개'),e('p','변경 요청 '+pending.size+'건 · 미승인 / 미게시'));
  for(const ch of pending.values()){const line=e('div');line.className='cms-admin-row';line.append(e('p',({add:'등록',update:'수정',remove:'목록 제외'})[ch.op]+' · '+ch.id),btn('후보 취소 '+ch.id,()=>{if(!active())return;pending.delete(ch.id);report()}));preview.append(line)}
  exportButton.disabled=!pending.size;
 }
 function stage(){
  require(active(),'관리자 세션이 종료되었습니다.');
  require(validDate(date.value)&&date.value>=base.sourceDate,'자료 기준일을 확인하세요.');
  const action=op.value,key=action==='add'?inputs.id.value.trim():select.value;
  require(key&&!pending.has(key),'대상 선택 또는 후보 중복 확인');
  require(action==='add'?!original.has(key):original.has(key),'기존 실적 ID 충돌');
  const change={op:action,id:key};
  if(action!=='remove'){
   const row={id:inputs.id.value.trim(),year:Number(inputs.year.value),period:inputs.period.value.trim(),institution:inputs.institution.value.trim(),title:inputs.title.value.trim(),people:inputs.people.value===''?null:Number(inputs.people.value),theme:inputs.theme.value};
   validRow(row,themes,date.value);
   require(row.id===key,'실적 ID 변경 불가');
   if(action==='update'){require(row.year===original.get(key).year,'연도 변경은 별도 검토');require(fields.some(k=>row[k]!==original.get(key)[k]),'변경된 내용이 없습니다.')}
   change.record=row;
  }
  require(pending.size<1000,'변경 후보는 1,000건까지 작성할 수 있습니다.');
  pending.set(key,change);
  try{report()}catch(err){pending.delete(key);report();throw err}
  message.textContent='변경 후보를 작성했습니다. 아직 공개되지 않았습니다.';
 }
 const confirmed=label('공개 가능한 내용만 작성했으며 별도 담당자 검토가 필요함을 확인합니다.','confirmed','checkbox');confirmed.value='yes';
 const actions=e('div');actions.className='cms-actions';
 const add=btn('변경 후보 추가',()=>{try{stage()}catch(err){message.textContent=err.message}});
 const exportButton=btn('검토 요청 JSON 저장',()=>{
  try{require(active(),'관리자 세션이 종료되었습니다.');require(confirmed.checked&&pending.size,'공개 범위 확인 및 변경 후보가 필요합니다.');require(validDate(date.value)&&date.value>=base.sourceDate,'자료 기준일 확인 필요');for(const ch of pending.values())if(ch.record)validRow(ch.record,themes,date.value);
   const data={baseSha256:hash,sourceDate:date.value,changes:[...pending.values()]};
   const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+'\n'],{type:'application/json'}));
   const a=e('a');a.href=url;a.download='osr-activity-review-'+date.value+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
   message.textContent='검토 요청 파일 생성 · 담당자 검토 및 GitHub 배포 절차가 별도로 필요합니다.';
  }catch(err){message.textContent=err.message}
 });
 exportButton.disabled=true;actions.append(add,exportButton);form.append(actions);
 form.addEventListener('submit',ev=>ev.preventDefault());op.addEventListener('change',mode);search.addEventListener('input',filter);select.addEventListener('change',()=>setRow(original.get(select.value)));date.addEventListener('change',()=>{confirmed.checked=false});
 panel.append(e('h2','공개 교육·행사 실적 변경 검토'),e('p','현재 공개 기록 '+fmt(base.records.length)+'개 · 기준일 '+base.sourceDate),e('p','개인정보·원자료·내부 검토증적은 입력하지 마세요. 이 화면은 로컬 검토 요청 파일만 생성하며 공개 승인, DB 저장 또는 배포 기능이 아닙니다. 화면을 나가면 미저장 후보가 사라집니다.'),btn('콘텐츠 관리로 돌아가기',()=>{if(!pending.size||confirm('작성한 후보를 종료하시겠습니까?'))back()}),message,form,preview);
 filter();mode();root.replaceChildren(panel);report();say('공개 실적 변경 후보 작성 화면');
}

const FORMAT='osr-public-activity-snapshot-v1',MAX_BYTES=16*1024*1024;
const exactKeys=(obj,keys)=>obj&&typeof obj==='object'&&!Array.isArray(obj)&&Object.keys(obj).length===keys.length&&keys.every(k=>Object.hasOwn(obj,k));
const hashBytes=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
function validateData(bytes){
 require(bytes.byteLength<=MAX_BYTES,'공개 자료 크기 한도 초과');
 const d=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
 require(exactKeys(d,['sourceDate','records','themes','themeMethod'])&&validDate(d.sourceDate)&&Array.isArray(d.records)&&d.records.length&&Array.isArray(d.themes)&&d.themes.length&&typeof d.themeMethod==='string'&&d.themeMethod.trim(),'공개 실적 자료 구조 오류');
 require(d.themes.every(t=>exactKeys(t,['id','label','description'])&&typeof t.id==='string'&&/^[a-z][a-z0-9-]*$/.test(t.id)&&typeof t.label==='string'&&t.label.trim()&&typeof t.description==='string'),'주제 정의 오류');
 const themes=new Map(d.themes.map(t=>[t.id,t.label])),seen=new Set();
 require(themes.size===d.themes.length,'주제 중복');
 for(const row of d.records){validRow(row,themes,d.sourceDate);require(!seen.has(row.id),'실적 ID 중복');seen.add(row.id)}
 require(Number.isSafeInteger(totals(d.records).people),'집계 범위 초과');
 return d;
}
function encodeBytes(bytes){const view=new Uint8Array(bytes);let binary='';for(let i=0;i<view.length;i+=32768)binary+=String.fromCharCode(...view.subarray(i,i+32768));return btoa(binary)}
async function verifySnapshot(packageData){
 require(exactKeys(packageData,['format','createdAt','sourceSha256','sourceDate','payloadBase64'])&&packageData.format===FORMAT,'지원하지 않는 백업 형식');
 require(typeof packageData.payloadBase64==='string'&&packageData.payloadBase64.length<=Math.ceil(MAX_BYTES/3)*4&&/^[A-Za-z0-9+/]*={0,2}$/.test(packageData.payloadBase64)&&packageData.payloadBase64.length%4===0,'백업 데이터 형식 또는 크기 오류');
 const bytes=Uint8Array.from(atob(packageData.payloadBase64),c=>c.charCodeAt(0));
 require(encodeBytes(bytes)===packageData.payloadBase64,'백업 인코딩 오류');
 const hash=await hashBytes(bytes);
 require(hash===packageData.sourceSha256,'백업 무결성 오류: SHA-256 불일치');
 const data=validateData(bytes);
 require(data.sourceDate===packageData.sourceDate,'백업 자료 기준일 불일치');
 return {data,hash};
}
function groups(rows,key){const result=new Map();for(const r of rows){if(!result.has(r[key]))result.set(r[key],[]);result.get(r[key]).push(r)}return result}
async function backup({root,back,authorized,btn,say}){
 require(authorized(),'최고관리자 권한 또는 세션 확인 필요');
 const generation=window.OSRCMS.sessionGeneration(),res=await fetch('/events/activity-records.json',{cache:'no-store',credentials:'omit'});
 if(!res.ok)throw Error('공개 실적 조회 실패');
 const bytes=await res.arrayBuffer(),base=validateData(bytes),hash=await hashBytes(bytes);
 require(authorized()&&window.OSRCMS.sessionGeneration()===generation,'세션이 변경되었습니다.');
 const panel=e('section');panel.id='activity-backup-panel';panel.className='cms-panel';
 const active=()=>authorized()&&window.OSRCMS.sessionGeneration()===generation&&root.contains(panel);
 const message=e('p');message.id='activity-backup-status';message.setAttribute('role','status');
 const result=e('section');result.id='activity-backup-result';
 const file=e('input');file.type='file';file.accept='.json,application/json';file.id='activity-backup-file';
 const label=e('label','비교할 공개 실적 백업 JSON');label.htmlFor=file.id;
 const current=totals(base.records);
 const line=(a,b)=>'기록 '+fmt(a.count)+' → '+fmt(b.count)+'개 · 인원 '+fmt(a.people)+' → '+fmt(b.people)+'명 · 미기재 '+fmt(a.missing)+' → '+fmt(b.missing)+'개';
 const exportButton=btn('공개 실적 백업 JSON 저장',()=>{
  require(active(),'관리자 세션이 종료되었습니다.');
  const pack={format:FORMAT,createdAt:new Date().toISOString(),sourceSha256:hash,sourceDate:base.sourceDate,payloadBase64:encodeBytes(bytes)};
  const url=URL.createObjectURL(new Blob([JSON.stringify(pack,null,2)+'\n'],{type:'application/json'}));
  const a=e('a');a.href=url;a.download='osr-activity-snapshot-'+base.sourceDate+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  message.textContent='백업 파일 생성 · 별도 보호된 업무 공간에 보관하세요.';
 });
 const compareButton=btn('무결성 검사 및 복구 영향 비교',async()=>{
  result.replaceChildren();message.textContent='';
  try{
   require(active(),'관리자 세션이 종료되었습니다.');
   const chosen=file.files[0];require(chosen&&chosen.size<=Math.ceil(MAX_BYTES/3)*4+65536,'백업 파일 선택 또는 크기 확인');
   const pack=JSON.parse(await chosen.text()),verified=await verifySnapshot(pack);
   require(active(),'관리자 세션이 종료되었습니다.');
   const old=verified.data,a=new Map(base.records.map(r=>[r.id,r])),b=new Map(old.records.map(r=>[r.id,r]));
   const added=[...b.keys()].filter(k=>!a.has(k)).sort(),removed=[...a.keys()].filter(k=>!b.has(k)).sort(),updated=[...a.keys()].filter(k=>b.has(k)&&fields.some(f=>a.get(k)[f]!==b.get(k)[f])).sort();
   result.append(e('h3','복구 영향 검토 (미적용)'),e('p','현재 기준일 '+base.sourceDate+' → 백업 기준일 '+old.sourceDate),e('p',line(current,totals(old.records))),e('p','복구 시 추가 '+fmt(added.length)+'개 · 제외 '+fmt(removed.length)+'개 · 수정 '+fmt(updated.length)+'개'),e('p',verified.hash===hash?'현재 원본과 바이트 동일':'현재 원본과 바이트 다름'),e('p',JSON.stringify(base.themes)===JSON.stringify(old.themes)&&base.themeMethod===old.themeMethod?'분류 정의 동일':'분류 정의 변경 · 별도 검토 필요'));
   if(old.sourceDate<base.sourceDate)result.append(e('p','이전 기준일 자료입니다. 공개 제외 사유와 복구 권한을 다시 확인해야 합니다.'));
   for(const [heading,ids] of [['복구 시 추가 ID',added],['복구 시 제외 ID',removed],['복구 시 수정 ID 및 필드',updated]]){
    const detail=e('details'),summary=e('summary',heading+' '+fmt(ids.length)+'개'),list=e('ul');
    for(const k of ids)list.append(e('li',k+(heading.startsWith('복구 시 수정')?' · '+fields.filter(f=>a.get(k)[f]!==b.get(k)[f]).join(', '):'')));
    detail.append(summary,list);result.append(detail);
   }
   for(const [key,title] of [['year','연도별 집계'],['theme','주제별 집계']]){
    const x=groups(base.records,key),y=groups(old.records,key),detail=e('details');detail.append(e('summary',title));
    const list=e('ul');for(const k of [...new Set([...x.keys(),...y.keys()])].sort())list.append(e('li',String(k)+' · '+line(totals(x.get(k)||[]),totals(y.get(k)||[]))));detail.append(list);result.append(detail);
   }
   message.textContent='무결성 검사 통과 · 복구 검토만 완료 (승인·복구 아님)';
  }catch(err){if(active()){result.replaceChildren();message.textContent='검토 실패: '+err.message}}
 });
 file.addEventListener('change',()=>{result.replaceChildren();message.textContent='';});
 const actions=e('div');actions.className='cms-actions';actions.append(exportButton,btn('콘텐츠 관리로 돌아가기',back));
 const form=e('div');form.className='cms-form';form.append(label,file,compareButton);
 panel.append(e('h2','공개 실적 백업·복구 검토'),e('p','공개 기록 '+fmt(current.count)+'개 · 기록상 인원 '+fmt(current.people)+'명 · 기준일 '+base.sourceDate),e('p','공개 실적 JSON만 백업합니다. 해시는 손상 확인용이며 진본·공개 승인을 보장하지 않습니다. 선택한 백업은 이 브라우저에서만 읽고 업로드하지 않습니다. 자동 복구·DB 쓰기·공개는 제공하지 않습니다.'),actions,message,form,result);
 root.replaceChildren(panel);say('공개 실적 백업 및 복구 영향 검토');
}

window.OSRActivityAdmin=Object.freeze({open,backup});
})();
