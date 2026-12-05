// Isolated adapter; not imported by production pages.
export function createMfaFlow(auth,{adoptVerifiedSession}={}) {
  const unwrap = ({data,error}) => { if(error) throw new Error("추가 인증 요청 실패"); return data; };
  let pending = false;
  async function exclusive(fn) {
    if(pending) throw new Error("인증 처리 중");
    pending=true; try{return await fn()}finally{pending=false}
  }
  const validId = id => {if(typeof id!=="string" || !id) throw new Error("인증수단 오류");return id};
  return Object.freeze({
    async factors(){return unwrap(await auth.mfa.listFactors())},
    async assurance(){return unwrap(await auth.mfa.getAuthenticatorAssuranceLevel())},
    async enroll(){return exclusive(async()=>unwrap(await auth.mfa.enroll({factorType:"totp",friendlyName:"OSR 관리자"})))},
    // Only call for the factor ID returned by this enrollment attempt, before successful verification.
    async discardUnverified(factorId){return exclusive(async()=>unwrap(await auth.mfa.unenroll({factorId:validId(factorId)})))},
    async verify(factorId,code){return exclusive(async()=>{
      validId(factorId);
      if(typeof code!=="string"||!/^\d{6}$/.test(code))throw new Error("6자리 인증번호를 입력하세요");
      const challenge=unwrap(await auth.mfa.challenge({factorId}));
      const verified=unwrap(await auth.mfa.verify({factorId,challengeId:validId(challenge.id),code}));
      const level=unwrap(await auth.mfa.getAuthenticatorAssuranceLevel());
      if(level.currentLevel!=="aal2")throw new Error("추가 인증 수준 확인 실패");
      if(adoptVerifiedSession){
        if(typeof verified?.access_token!=="string"||!verified.access_token)throw new Error("MFA 토큰 응답 오류");
        await adoptVerifiedSession(verified);
      }
      return level.currentLevel;
    })}
  });
}
