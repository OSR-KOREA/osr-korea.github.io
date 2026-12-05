// Optional OSR CMS MFA screen coordinator. Imported only with mfaEnabled=true.
// No server config, role policy or real account is changed by this module.
import {createCmsRestMfaFlow} from '../tools/mfa-rest-flow.mjs';
import {startMfaGate} from '../tools/mfa-gate.mjs';

export async function completeMfaGate({cms,mount,signal,enrollmentRequired=false,onCleanupError=()=>{},timeoutMs=300000}={}){
 if(!cms||!mount)throw Error('추가 인증 화면 연결 오류');
 if(signal?.aborted)throw Error('추가 인증이 취소되었습니다.');
 const controller=new AbortController();
 let panel,done=false;
 const timeout=setTimeout(()=>controller.abort(),timeoutMs);
 const forwardAbort=()=>controller.abort();
 signal?.addEventListener('abort',forwardAbort,{once:true});
 try{
  const flow=createCmsRestMfaFlow(cms);
  return await new Promise((resolve,reject)=>{
   const finish=(ok,value)=>{if(done)return;done=true;ok?resolve(value):reject(new Error(value))};
   controller.signal.addEventListener('abort',()=>finish(false,'추가 인증이 취소되거나 시간이 만료되었습니다.'),{once:true});
   startMfaGate(mount,flow,{
    enrollmentRequired,signal:controller.signal,
    onReady:state=>finish(true,state),
    onBlocked:()=>finish(false,'인증수단 확인에 실패했습니다. 로그인부터 다시 진행하세요.'),
    onCancel:()=>finish(false,'추가 인증을 취소했습니다.'),
    onCleanupError
   }).then(result=>{
    panel=result.panel;
    if(controller.signal.aborted)panel?.dispose();
   },()=>finish(false,'추가 인증 화면을 시작하지 못했습니다.'));
  });
 }finally{
  clearTimeout(timeout);
  signal?.removeEventListener('abort',forwardAbort);
  controller.abort();
  panel?.dispose();
  mount.replaceChildren();
 }
}
