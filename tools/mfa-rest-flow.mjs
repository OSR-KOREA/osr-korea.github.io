// Opt-in GoTrue REST MFA adapter. Not loaded by production administrator pages.
// Reuses OSRCMS.request() and OSRCMS.adoptMfaSession() so no second Auth client
// stores, refreshes, or sends a different CMS access token.
// Endpoints and response shapes match the official Supabase Auth GoTrue source.
export function createCmsRestMfaFlow(cms){
 if(!cms||typeof cms.request!=="function"||typeof cms.adoptMfaSession!=="function"||
    typeof cms.sessionGeneration!=="function"||!cms.sessionLevel())
   throw new Error("활성 CMS 관리자 인증 세션이 필요합니다.");
 const generation=cms.sessionGeneration(),pending=new Set();
 let busy=false;
 function sameSession(){
  if(cms.sessionGeneration()!==generation||!cms.sessionLevel())
   throw new Error("추가 인증 중 기존 로그인 세션이 종료되었습니다.");
 }
 function idOf(id){
  if(typeof id!=="string"||!/^[0-9a-z-]{1,128}$/i.test(id))
   throw new Error("인증수단 식별자 오류");
  return encodeURIComponent(id);
 }
 async function one(fn){
  if(busy)throw new Error("다른 추가 인증 요청이 진행 중입니다.");
  busy=true;
  try{return await fn()}finally{busy=false}
 }
 async function user(){
  sameSession();
  const u=await cms.request("/auth/v1/user",{auth:true});
  sameSession();
  if(!u||!Array.isArray(u.factors))throw new Error("인증수단 조회 응답 오류");
  return u;
 }
 function classified(factors){
  const all=factors,verified=all.filter(x=>x.status==="verified");
  return {all,totp:verified.filter(x=>x.factor_type==="totp"),
    phone:verified.filter(x=>x.factor_type==="phone"),
    webauthn:verified.filter(x=>x.factor_type==="webauthn")};
 }
 return Object.freeze({
  async factors(){return classified((await user()).factors)},
  async assurance(){
   const u=await user();
   const currentLevel=cms.sessionLevel();
   return {currentLevel,nextLevel:u.factors.some(x=>x.status==="verified")?"aal2":currentLevel};
  },
  async enroll(){return one(async()=>{
   sameSession();
   const r=await cms.request("/auth/v1/factors",{
    auth:true,method:"POST",data:{factor_type:"totp",friendly_name:"OSR 관리자"}});
   sameSession();
   if(!r?.id||r.type!=="totp"||!r.totp?.secret)throw Error("인증수단 등록 응답 오류");
   pending.add(r.id);
   return r;
  })},
  async discardUnverified(id){return one(async()=>{
   const encoded=idOf(id);
   if(!pending.has(id))throw new Error("이번 등록에서 생성한 인증수단만 정리할 수 있습니다.");
   sameSession();
   const r=await cms.request("/auth/v1/factors/"+encoded,{auth:true,method:"DELETE"});
   pending.delete(id);return r;
  })},
  async verify(id,code){return one(async()=>{
   const encoded=idOf(id);
   if(typeof code!=="string"||!/^\\d{6}$/.test(code))throw Error("6자리 인증번호를 입력하세요");
   sameSession();
   if(!pending.has(id)){
    const verified=(await user()).factors.some(f=>f.id===id&&f.status==="verified"&&f.factor_type==="totp");
    if(!verified)throw new Error("검증된 TOTP 인증수단이 아닙니다.");
   }
   const challenge=await cms.request("/auth/v1/factors/"+encoded+"/challenge",{auth:true,method:"POST",data:{}});
   sameSession();
   if(typeof challenge?.id!=="string"||!challenge.id)throw Error("인증 요청 응답 오류");
   const session=await cms.request("/auth/v1/factors/"+encoded+"/verify",{
     auth:true,method:"POST",data:{challenge_id:challenge.id,code}});
   sameSession();
   await cms.adoptMfaSession(session,{expectedGeneration:generation});
   pending.delete(id);
   return "aal2";
  })}
 });
}
