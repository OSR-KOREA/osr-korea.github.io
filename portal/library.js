(()=>{
 'use strict';
 const form=document.getElementById('library-search'),status=document.getElementById('library-count');
 if(!form)return;
 const rows=[...document.querySelectorAll('.osr-pub-item')];
 const normalize=s=>s.normalize('NFKC').toLowerCase();
 for(const row of rows){
  const heading=row.querySelector('h4'),summary=row.querySelector('details summary'),section=row.querySelector('.osr-pub-text');
  if(!heading||!summary||!section||!row.id)continue;
  const title=heading.textContent.trim();
  summary.setAttribute('aria-label',title+' 상세정보');
  const link=document.createElement('a');
  link.className='osr-pub-permalink';
  link.href='#'+row.id;
  link.textContent='이 자료의 개별 주소';
  link.setAttribute('aria-label',title+' 개별 주소');
  section.append(link);
  link.addEventListener('click',()=>{if(location.hash==='#'+row.id)reveal()});
 }
 function render(){
  const terms=normalize(form.elements.query.value.trim()).split(/\s+/).filter(Boolean),type=form.elements.type.value;
  let count=0;
  for(const row of rows){
   const detailType=row.querySelector('dl dd');
   row.hidden=!terms.every(term=>normalize(row.textContent).includes(term))||
    !!(type&&detailType?.textContent.trim()!==type);
   if(!row.hidden)count++;
  }
  status.textContent='전체 '+rows.length+'종 · 검색 결과 '+count+'종'+(count?'':' · 검색어 또는 자료 유형을 변경하세요.');
 }
 function reveal(){
  const row=rows.find(item=>'#'+item.id===location.hash);
  if(!row)return;
  form.reset();
  render();
  const details=row.querySelector('details'),summary=details?.querySelector('summary');
  if(details)details.open=true;
  row.scrollIntoView({block:'start'});
  summary?.focus({preventScroll:true});
 }
 form.addEventListener('submit',event=>{event.preventDefault();render()});
 form.addEventListener('input',render);
 form.addEventListener('reset',()=>setTimeout(render,0));
 window.addEventListener('hashchange',reveal);
 render();reveal();
})();