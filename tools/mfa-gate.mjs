// Isolated preflight. Not imported by production pages.
// Client-side gating must be paired with approved server-side authorization before enforcement.
import {mountMfaPanel} from "./mfa-panel.mjs";

const blocked=reason=>Object.freeze({kind:"blocked",reason});
export async function chooseMfaGate(flow,{enrollmentRequired=false,signal}={}){
  if(signal?.aborted)return blocked("cancelled");
  try{
    const a=await flow.assurance();
    if(signal?.aborted)return blocked("cancelled");
    if(!a||typeof a.currentLevel!=="string"||typeof a.nextLevel!=="string")
      return blocked("invalid-assurance");
    if(a.currentLevel==="aal2"&&a.nextLevel==="aal2")
      return Object.freeze({kind:"ready",level:"aal2"});
    if(a.currentLevel==="aal1"&&a.nextLevel==="aal1")
      return Object.freeze({kind:enrollmentRequired?"enroll":"legacy",level:"aal1"});
    if(a.currentLevel==="aal2"&&a.nextLevel==="aal1")
      return blocked("stale-session");
    if(a.currentLevel==="aal1"&&a.nextLevel==="aal2"){
      const factors=await flow.factors();
      if(signal?.aborted)return blocked("cancelled");
      // Permit recovery with a second verified TOTP device. Do not silently
      // pick the first device when multiple distinct factors are enrolled.
      const ids=[...new Set((Array.isArray(factors?.totp)?factors.totp:[])
        .filter(f=>typeof f?.id==="string"&&f.id.length>0&&
          (!f.status||f.status==="verified")&&
          (!f.factor_type||f.factor_type==="totp")).map(f=>f.id))];
      if(ids.length===0||ids.length>10)return blocked("registered-factor-unavailable");
      return ids.length===1
        ? Object.freeze({kind:"challenge",factorId:ids[0]})
        : Object.freeze({kind:"challenge",factorId:ids[0],factorIds:Object.freeze(ids)});
    }
    return blocked("unsupported-assurance");
  }catch{return blocked(signal?.aborted?"cancelled":"auth-check-failed")}
}

export async function startMfaGate(root,flow,{
  enrollmentRequired=false,signal,onReady=()=>{},onBlocked=()=>{},
  onCancel=()=>{},onCleanupError=()=>{}
}={}){
  const gate=await chooseMfaGate(flow,{enrollmentRequired,signal});
  // An old asynchronous login check must not revive UI after logout or session expiry.
  if(signal?.aborted)return Object.freeze({gate:blocked("cancelled")});
  if(gate.kind==="blocked"){
    // Do not present an unsafe alternative login path when factor checks fail.
    const notice=document.createElement("p");
    notice.setAttribute("role","alert");
    notice.textContent="추가 인증 상태를 확인하지 못했습니다. 세션을 종료하고 관리자에게 문의하세요.";
    root.replaceChildren(notice);
    onBlocked(gate.reason);
    return Object.freeze({gate});
  }
  if(gate.kind==="ready"||gate.kind==="legacy"){
    root.replaceChildren();
    onReady(Object.freeze({level:gate.level,mfa:gate.kind==="ready"}));
    return Object.freeze({gate});
  }
  const panel=mountMfaPanel(root,flow,{
    onVerified:()=>onReady(Object.freeze({level:"aal2",mfa:true})),
    onCancel,onCleanupError
  });
  if(gate.kind==="challenge"){
    if(gate.factorIds?.length>1)panel.chooseVerifiedFactors(gate.factorIds);
    else panel.challenge(gate.factorId);
  }
  signal?.addEventListener("abort",()=>panel.dispose(),{once:true});
  return Object.freeze({gate,panel});
}
