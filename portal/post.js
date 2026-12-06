(async()=>{
 'use strict';
 const params=new URLSearchParams(location.search);
 const kind=params.get('kind'),id=params.get('id');
 const status=document.getElementById('post-status');
 const container=document.getElementById('post-content');
 const share=document.getElementById('post-share');
 const cms=window.OSRCMS;
 const today=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Seoul'}).format(new Date());
 const el=(tag,text)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node};
 if(!['event','notice','media'].includes(kind)||!id||!/^[a-zA-Z0-9-]{1,80}$/.test(id)){
  status.textContent='올바른 게시물 주소가 아닙니다.';return;
 }
 if(kind==='event'&&id.startsWith('education-record-')){status.textContent='개별 공개가 확인되지 않은 교육기록입니다. 연도별 교육·활동 인원 현황을 이용해 주세요.';return;}
 let local=[],partial=false;
 if(kind==='event'){
  local=(window.OSR_EVENTS||[]).filter(item=>item?.id&&!String(item.id).startsWith('education-record-')&&item.source_name!=='제공 교육·활동 기록').map(item=>({...item,body:item.summary,event_date:item.date}));
 }else if(kind==='notice'){
  try{
   const response=await fetch('/notices/notices.json',{cache:'no-store'});
   if(!response.ok)throw Error('notice source unavailable');
   const all=await response.json();
   if(!Array.isArray(all))throw Error('invalid notice source');
   local=all.filter(item=>item?.status==='published'&&typeof item.date==='string'&&item.date<=today())
     .map(item=>({...item,event_date:item.date}));
  }catch{partial=true}
 }
 let record=local.find(item=>item.id===id);
 if(!record&&cms?.ready){
  try{
   const remote=await cms.publicRows(kind);
   record=remote.find(item=>item.id===id&&item.status==='published'&&(kind!=='event'||item.source_name!=='제공 교육·활동 기록')&&
     (kind!=='notice'||(typeof item.event_date==='string'&&item.event_date<=today())));
  }catch{partial=true}
 }
 if(!record){
  status.textContent=partial?'게시물을 확인할 수 없습니다. 일부 온라인 자료 조회에 실패했습니다.':'공개 게시물을 찾을 수 없습니다.';
  return;
 }
 container.append(
  el('h2',record.title),
  el('p',[record.event_date,record.category,record.source_name,record.location,record.organizer,record.audience].filter(Boolean).join(' · ')),
  el('p',record.body||'')
 );
 for(const photo of [record.image_url?{src:record.image_url,alt:record.image_alt}:null,...(record.photos||[])].filter(Boolean)){
  try{
   const url=new URL(photo.src,location.origin+'/events/');
   if(!['http:','https:'].includes(url.protocol)||url.username||url.password)continue;
   const image=el('img');
   image.src=url.href;image.alt=photo.alt||record.title;image.loading='lazy';
   container.append(image);
  }catch{}
 }
 for(const source of [record.source_url?{href:record.source_url,label:'원문 또는 관련 자료'}:null,...(record.links||[])].filter(Boolean)){
  try{
   const url=new URL(source.href,location.origin+(kind==='event'?'/events/':'/notices/'));
   if(!['http:','https:'].includes(url.protocol)||url.username||url.password)continue;
   const link=el('a',source.label||'관련 자료');link.href=url.href;
   link.target='_blank';link.rel='noopener noreferrer';
   container.append(link);
  }catch{}
 }
 document.title=record.title+' | 한국아웃도어안전연구소';
 container.hidden=false;
 status.textContent=partial?'공개 게시물 · 일부 온라인 자료 조회 실패':'공개 게시물';
 share.hidden=false;
 share.addEventListener('click',async()=>{
  const url=location.origin+'/post/?kind='+kind+'&id='+encodeURIComponent(id);
  try{
   if(navigator.share)await navigator.share({title:record.title,url});
   else{await navigator.clipboard.writeText(url);status.textContent='링크를 복사했습니다.'}
  }catch{status.textContent='공유가 완료되지 않았습니다. 주소창의 링크를 복사해 주세요.'}
 });
})();