// Optional owner-only first (AAL1) and backup (AAL2) TOTP enrollment screen.
// Requires an RLS-validated owner role before opening and before enrollment.
// Disabled in production by default.
// It cannot delete existing verified authenticators or expose their secrets.
import {createCmsRestMfaFlow} from '../tools/mfa-rest-flow.mjs';
import {mountMfaPanel} from '../tools/mfa-panel.mjs';

export async function showBackupEnrollment({
  cms,host,signal,mode='backup',onReturn=()=>{},onComplete=()=>{},onCleanupError=()=>{}
}={}){
 const initialMode=mode==='initial';
 if(!['initial','backup'].includes(mode))throw Error('인증 앱 등록 모드 오류');
 if(!cms||!host||cms.sessionLevel()!==(initialMode?'aal1':'aal2'))
  throw Error(initialMode?'기존 로그인 이후 첫 인증 앱을 등록하세요.':'추가 인증 완료 후 예비 인증 앱을 등록하세요.');
 if(signal?.aborted)throw Error('관리자 세션이 종료되었습니다.');
 const e=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 const expectedGeneration=cms.sessionGeneration();
 // Owner visibility is not enough: check server RLS before opening this view
 // and again immediately before submitting a new factor enrollment.
 async function requireOwner(){
  const owners=await cms.request('/rest/v1/osr_admins?select=role&role=eq.owner&limit=1',{auth:true});
  if(signal?.aborted||cms.sessionGeneration()!==expectedGeneration||
     cms.sessionLevel()!==(initialMode?'aal1':'aal2'))
    throw Error('관리자 세션이 종료되었습니다.');
  if(!Array.isArray(owners)||owners.length!==1||owners[0]?.role!=='owner')
    throw Error('최고관리자 승인 계정만 인증 앱을 등록할 수 있습니다.');
 }
 await requireOwner();
 const flow=createCmsRestMfaFlow(cms);
 const guardedFlow=Object.freeze({...flow,async enroll(){await requireOwner();return flow.enroll();}});
 const initial=await flow.factors();
 if(signal?.aborted||cms.sessionGeneration()!==expectedGeneration||
    cms.sessionLevel()!==(initialMode?'aal1':'aal2'))
   throw Error('관리자 세션이 종료되었습니다.');
 const originals=new Set(initial.totp.map(f=>f.id));
 if(initialMode && initial.all.some(f=>f.status==='verified'))throw Error('이미 등록된 인증 앱을 먼저 확인하세요.');
 if(!initialMode && !originals.size)throw Error('기존 인증 앱 등록이 확인되지 않았습니다.');
 if(initial.all.length>=10)throw Error('등록 가능한 인증수단 수의 상한을 확인하세요.');
 let panel=null,disposed=false,checking=false;
 const cancelHandler=()=>{if(disposed)return;dispose();onReturn();};
 const abortHandler=()=>{if(!disposed)dispose();};
 const dispose=()=>{if(disposed)return;disposed=true;signal?.removeEventListener('abort',abortHandler);panel?.dispose();host.replaceChildren();};
 signal?.addEventListener('abort',abortHandler,{once:true});
 function renderStart(message=''){
  if(disposed)return;
  const title=e('h2',initialMode?'첫 인증 앱 등록':'예비 인증 앱 등록');
  const description=e('p',initialMode
   ?'현재 인증 앱이 등록되지 않았습니다. 본인 소유의 인증 앱을 등록하세요. QR코드나 등록키를 공유하거나 저장하지 마세요.'
   :'현재 인증 앱 '+originals.size+'개가 확인됐습니다. 기존 인증 앱과 별도의 기기에 예비 인증 앱을 등록하세요. QR코드나 등록키를 공유하거나 저장하지 마세요.');
  const note=e('p',initialMode
   ?'첫 인증 앱을 등록한 뒤에는 별도 기기에 예비 인증 앱을 추가하고 실제 재로그인을 확인하세요.'
   :'두 번째 인증 앱을 실제로 재로그인 시험하기 전에는 서버 측 MFA 강제를 적용하지 마세요.');
  const status=e('p',message);status.setAttribute('role','status');
  const start=e('button',initialMode?'첫 인증 앱 등록 시작':'예비 인증 앱 등록 시작');start.type='button';
  start.addEventListener('click',()=>{if(disposed)return;panel=mountMfaPanel(host,guardedFlow,{
   onVerified:async()=>{
    if(disposed||checking)return;checking=true;
    try{
     const next=await createCmsRestMfaFlow(cms).factors();
     if(!next.totp.some(f=>!originals.has(f.id)))throw Error('추가 인증 앱 등록 여부를 확인하지 못했습니다.');
     if(signal?.aborted||cms.sessionLevel()!=='aal2')throw Error('인증 세션 종료');
     dispose();onComplete(next.totp.length);
    }catch{if(!disposed)renderStart('추가 인증 앱 등록 확인에 실패했습니다. 재로그인 후 인증수단 목록을 점검하세요.');}
    finally{checking=false;}
   },
   onCancel:renderStart,
   onCleanupError:message=>{onCleanupError(message)}
  });void panel.startEnrollment();});
  const back=e('button','관리자로 돌아가기');back.type='button';back.addEventListener('click',cancelHandler);
  host.replaceChildren(title,description,note,status,start,back);
 }
 renderStart();
 return Object.freeze({dispose});
}
