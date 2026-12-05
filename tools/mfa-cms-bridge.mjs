// Isolated integration seam. No production page imports this module yet.
// Never initialize a second persistent Auth session for CMS REST requests.
import {createMfaFlow} from './mfa-flow.mjs';
export function createCmsMfaFlow(cms,auth) {
 if(!cms||typeof cms.adoptMfaSession!=='function'||typeof cms.sessionGeneration!=='function'||!cms.sessionLevel())
   throw new Error('MFA 연결을 위한 활성 관리자 세션이 없습니다.');
 if(!auth?.mfa||typeof auth.mfa.verify!=='function')throw new Error('공식 인증 SDK가 준비되지 않았습니다.');
 const expectedGeneration=cms.sessionGeneration();
 return createMfaFlow(auth,{
   adoptVerifiedSession:verified=>cms.adoptMfaSession(verified,{expectedGeneration})
 });
}
