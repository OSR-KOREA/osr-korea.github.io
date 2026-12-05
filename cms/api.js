
(()=>{'use strict';
const cfg=window.OSR_CMS||{}, ready=/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(cfg.url||'')&&(/^sb_publishable_[A-Za-z0-9_-]+$/.test(cfg.key||''));let token='',expiresAt=0,userId='',sessionAal='aal1',sessionGeneration=0,loginAttempt=0;
function clear(){token='';expiresAt=0;userId='';sessionAal='aal1';sessionGeneration++;loginAttempt++}
function claimsOf(jwt){try{const b=jwt.split('.')[1];if(!b)return null;return JSON.parse(atob(b.replace(/-/g,'+').replace(/_/g,'/')))}catch{return null}}
function expired(){clear();window.dispatchEvent(new Event('osr-session-expired'))}
const safe=v=>{try{const u=new URL(v);return ['https:','http:'].includes(u.protocol)&&!u.username&&!u.password?u.href:null}catch{return null}};
async function request(path,{method='GET',data,body,auth=false,headers={}}={}){
if(!ready)throw Error('OSR 전용 서버 미연동');if(auth&&(!token||Date.now()>=expiresAt)){expired();throw Error('로그인 세션이 만료되었습니다.')}
const priorGeneration=sessionGeneration,priorToken=auth?token:'';
const h={apikey:cfg.key,...(auth?{Authorization:'Bearer '+priorToken}:{}),...headers};
if(data!==undefined){h['Content-Type']='application/json';body=JSON.stringify(data)}
const res=await fetch(cfg.url+path,{method,headers:h,body,cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(20000)});
if(auth&&res.status===401){if(sessionGeneration===priorGeneration&&token===priorToken)expired();throw Error('로그인 세션이 만료되었습니다.')}if(auth&&(sessionGeneration!==priorGeneration||token!==priorToken))throw Error('요청 중 인증 상태가 변경되었습니다.');if(!res.ok)throw Error('요청 실패 (HTTP '+res.status+')');if(res.status===204)return null;const t=await res.text();if(auth&&(sessionGeneration!==priorGeneration||token!==priorToken))throw Error('응답 처리 중 인증 상태가 변경되었습니다.');return t?JSON.parse(t):null;
}
const api={ready,safe,request,
async login(email,password){
const priorGeneration=sessionGeneration,attempt=++loginAttempt;
const s=await request('/auth/v1/token?grant_type=password',{method:'POST',data:{email,password}});
if(sessionGeneration!==priorGeneration||loginAttempt!==attempt)throw Error('로그인 중 인증 상태가 변경되었습니다.');
const candidate=typeof s?.access_token==='string'?s.access_token:'',expiry=Date.now()+Number(s?.expires_in||0)*1000;
if(!candidate||!s?.user?.id||!Number.isFinite(expiry)||expiry<=Date.now())throw Error('인증 세션 응답 오류');
token=candidate;expiresAt=expiry;userId=s.user.id;sessionAal='aal1';sessionGeneration++;return s.user;
},
// Opt-in session handoff only. No production UI calls this until real-account acceptance.
// A server-validated Supabase AAL2 access token replaces, never duplicates, the CMS token.
async adoptMfaSession(session,{expectedGeneration}={}){
if(!ready||!token||!userId||Date.now()>=expiresAt)throw Error('유효한 관리자 로그인 세션이 없습니다.');
if(expectedGeneration!==undefined&&expectedGeneration!==sessionGeneration)throw Error('MFA 인증 시작 이후 로그인 세션이 변경되었습니다.');
const previous=token,generation=sessionGeneration,candidate=session?.access_token;
if(typeof candidate!=='string'||candidate.length>8192)throw Error('MFA 인증 세션 응답 오류');
const c=claimsOf(candidate),now=Date.now();
if(!c||c.aal!=='aal2'||c.sub!==userId||!Number.isFinite(Number(c.exp))||Number(c.exp)*1000<=now)throw Error('MFA 인증 수준 또는 세션 정보 오류');
const response=await fetch(cfg.url+'/auth/v1/user',{headers:{apikey:cfg.key,Authorization:'Bearer '+candidate},cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(20000)});
if(!response.ok)throw Error('MFA 인증 서버 검증 실패');
const verified=await response.json();
if(token!==previous||sessionGeneration!==generation||Date.now()>=expiresAt)throw Error('MFA 인증 중 기존 세션이 종료되었습니다.');
if(!verified||verified.id!==userId)throw Error('MFA 인증 계정 불일치');
const candidateExpiry=Math.min(Number(c.exp)*1000,Number(session.expires_in)>0?Date.now()+Number(session.expires_in)*1000:Infinity);
if(!Number.isFinite(candidateExpiry)||candidateExpiry<=Date.now())throw Error('MFA 인증 만료 정보 오류');
token=candidate;expiresAt=candidateExpiry;sessionAal='aal2';sessionGeneration++;
return Object.freeze({level:'aal2',expiresAt});
},
async logout(){
const priorToken=token;
// Immediately invalidate the local bearer. A slow server logout must not
// erase a later login (or let the old bearer authorize further UI requests).
clear();
if(!priorToken)return;
const res=await fetch(cfg.url+'/auth/v1/logout',{
method:'POST',headers:{apikey:cfg.key,Authorization:'Bearer '+priorToken},
cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(20000)
});
if(!res.ok)throw Error('서버 로그아웃 확인 실패');
},
clear,sessionExpiresAt(){return expiresAt},sessionLevel(){return token&&expiresAt>Date.now()?sessionAal:null},sessionGeneration(){return sessionGeneration},
async rows(kind,auth=false){const fields='id,kind,title,event_date,category,body,location,organizer,audience,source_name,source_url,image_path,image_alt,status,pinned,updated_at';const all=[];for(let offset=0;;offset+=500){const part=await request('/rest/v1/osr_posts?select='+fields+(kind?'&kind=eq.'+encodeURIComponent(kind):'')+(!auth?'&status=eq.published':'')+'&order=pinned.desc,event_date.desc,id.asc&limit=500&offset='+offset,{auth});if(!Array.isArray(part))throw Error('자료 응답 오류');all.push(...part);if(part.length<500)return all}},
async sign(path,auth=false){if(!path)return null;const r=await request('/storage/v1/object/sign/osr-media/'+path.split('/').map(encodeURIComponent).join('/'),{method:'POST',data:{expiresIn:300},auth});const s=r.signedURL||r.signedUrl;if(typeof s!=='string'||!s.startsWith('/object/sign/osr-media/'))throw Error('사진 주소 오류');return cfg.url+'/storage/v1'+s},
async publicRows(kind){if(!ready)return [];const rows=await api.rows(kind);return Promise.all(rows.map(async r=>({...r,image_url:r.image_path?await api.sign(r.image_path).catch(()=>null):null})))},
async legacyEvents(){try{return (await api.publicRows('event')).map(r=>({id:r.id,title:r.title,date:r.event_date,category:r.category,location:r.location,organizer:r.organizer,audience:r.audience,summary:r.body,photos:r.image_url?[{src:r.image_url,alt:r.image_alt||r.title}]:[],links:r.source_url?[{href:r.source_url,label:'관련 자료'}]:[]}))}catch{api.warn();return []}},
async legacyNotices(){try{return (await api.publicRows('notice')).map(r=>({id:r.id,title:r.title,date:r.event_date,category:r.category,body:r.body,status:'published',pinned:r.pinned,links:r.source_url?[{href:r.source_url,label:'관련 자료'}]:[]}))}catch{api.warn();return []}},
warn(){const n=document.createElement('p');n.setAttribute('role','status');n.textContent='온라인 자료 조회에 실패했습니다. 기존 공개 자료만 표시합니다.';document.querySelector('#main')?.append(n)}
};window.OSRCMS=Object.freeze(api)})();
