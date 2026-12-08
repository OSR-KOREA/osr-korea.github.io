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
window.OSRActivityAdmin=Object.freeze({open});
})();
