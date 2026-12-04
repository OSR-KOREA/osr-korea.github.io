
(()=>{'use strict';
const cfg=window.OSR_CMS||{}, ready=/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(cfg.url||'')&&(/^sb_publishable_[A-Za-z0-9_-]+$/.test(cfg.key||''));let token='',expiresAt=0;
function clear(){token='';expiresAt=0}
function expired(){clear();window.dispatchEvent(new Event('osr-session-expired'))}
const safe=v=>{try{const u=new URL(v);return ['https:','http:'].includes(u.protocol)&&!u.username&&!u.password?u.href:null}catch{return null}};
async function request(path,{method='GET',data,body,auth=false,headers={}}={}){
if(!ready)throw Error('OSR 전용 서버 미연동');if(auth&&(!token||Date.now()>=expiresAt)){expired();throw Error('로그인 세션이 만료되었습니다.')}
const h={apikey:cfg.key,...(auth?{Authorization:'Bearer '+token}:{}),...headers};
if(data!==undefined){h['Content-Type']='application/json';body=JSON.stringify(data)}
const res=await fetch(cfg.url+path,{method,headers:h,body,cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(20000)});
if(auth&&res.status===401){expired();throw Error('로그인 세션이 만료되었습니다.')}if(!res.ok)throw Error('요청 실패 (HTTP '+res.status+')');if(res.status===204)return null;const t=await res.text();return t?JSON.parse(t):null;
}
const api={ready,safe,request,async login(email,password){const s=await request('/auth/v1/token?grant_type=password',{method:'POST',data:{email,password}});token=s.access_token||'';expiresAt=Date.now()+Number(s.expires_in||0)*1000;if(!token||!Number.isFinite(expiresAt)||expiresAt<=Date.now()){clear();throw Error('인증 세션 응답 오류')}return s.user},async logout(){try{if(token)await request('/auth/v1/logout',{method:'POST',auth:true})}finally{clear()}},clear,sessionExpiresAt(){return expiresAt},
async rows(kind,auth=false){const fields='id,kind,title,event_date,category,body,location,organizer,audience,source_name,source_url,image_path,image_alt,status,pinned,updated_at';const all=[];for(let offset=0;;offset+=500){const part=await request('/rest/v1/osr_posts?select='+fields+(kind?'&kind=eq.'+encodeURIComponent(kind):'')+(!auth?'&status=eq.published':'')+'&order=pinned.desc,event_date.desc,id.asc&limit=500&offset='+offset,{auth});if(!Array.isArray(part))throw Error('자료 응답 오류');all.push(...part);if(part.length<500)return all}},
async sign(path,auth=false){if(!path)return null;const r=await request('/storage/v1/object/sign/osr-media/'+path.split('/').map(encodeURIComponent).join('/'),{method:'POST',data:{expiresIn:300},auth});const s=r.signedURL||r.signedUrl;if(typeof s!=='string'||!s.startsWith('/object/sign/osr-media/'))throw Error('사진 주소 오류');return cfg.url+'/storage/v1'+s},
async publicRows(kind){if(!ready)return [];const rows=await api.rows(kind);return Promise.all(rows.map(async r=>({...r,image_url:r.image_path?await api.sign(r.image_path).catch(()=>null):null})))},
async legacyEvents(){try{return (await api.publicRows('event')).map(r=>({id:r.id,title:r.title,date:r.event_date,category:r.category,location:r.location,organizer:r.organizer,audience:r.audience,summary:r.body,photos:r.image_url?[{src:r.image_url,alt:r.image_alt||r.title}]:[],links:r.source_url?[{href:r.source_url,label:'관련 자료'}]:[]}))}catch{api.warn();return []}},
async legacyNotices(){try{return (await api.publicRows('notice')).map(r=>({id:r.id,title:r.title,date:r.event_date,category:r.category,body:r.body,status:'published',pinned:r.pinned,links:r.source_url?[{href:r.source_url,label:'관련 자료'}]:[]}))}catch{api.warn();return []}},
warn(){const n=document.createElement('p');n.setAttribute('role','status');n.textContent='온라인 자료 조회에 실패했습니다. 기존 공개 자료만 표시합니다.';document.querySelector('#main')?.append(n)}
};window.OSRCMS=Object.freeze(api)})();
