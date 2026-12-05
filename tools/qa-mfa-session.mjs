// Isolated node-based contract tests. No real Supabase credentials or network.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {createCmsMfaFlow} from './mfa-cms-bridge.mjs';
const source=fs.readFileSync(new URL('../cms/api.js',import.meta.url),'utf8');
const user='owner-fixture',origin='https://fake-osr-project.supabase.co';
const jwt=(overrides={})=>{
 const payload={sub:user,aal:'aal2',exp:Math.floor(Date.now()/1000)+3600,...overrides};
 return [Buffer.from('{"alg":"HS256"}').toString('base64url'),Buffer.from(JSON.stringify(payload)).toString('base64url'),'mock-signature'].join('.');
};
const response=(data,status=200)=>({ok:status>=200&&status<300,status,async text(){return JSON.stringify(data)},async json(){return data}});
const defer=()=>{let resolve;const promise=new Promise(r=>resolve=r);return {promise,resolve}};
function fixture({authUser=user,restHandler}={}){
 const calls=[],events=[];
 let loginGate=null,userGate=null,logoutGate=null,loginQueue=[];
 const win={OSR_CMS:{url:origin,key:'sb_publishable_FIXTURE_only'},dispatchEvent:event=>events.push(event.type)};
 async function fetch(url,options={}){
  calls.push({url,auth:options.headers?.Authorization||''});
  if(url.includes('/auth/v1/token?'))return loginQueue.length?loginQueue.shift().promise:(loginGate?loginGate.promise:response({access_token:'original-AAL1-token',expires_in:3600,user:{id:user}}));
  if(url.endsWith('/auth/v1/user'))return userGate?userGate.promise:response({id:authUser});
  if(url.endsWith('/auth/v1/logout'))return logoutGate?logoutGate.promise:{ok:true,status:204,text:async()=>''};
  if(restHandler)return restHandler(url,options);
  return response([{id:'mock'}]);
 }
 const context={window:win,fetch,URL,AbortSignal,atob,Date,Event:class{constructor(type){this.type=type}},document:{querySelector:()=>null}};
 vm.runInNewContext(source,context);
 return {api:win.OSRCMS,calls,events,setLoginGate:g=>loginGate=g,setLoginQueue:q=>loginQueue=q,setLogoutGate:g=>logoutGate=g,setUserGate:g=>userGate=g};
}
test('MFA handoff validates candidate with Auth server and reuses one CMS token',async()=>{
 const {api,calls}=fixture();await api.login('fixture@example.invalid','fake');
 assert.equal(api.sessionLevel(),'aal1');
 const candidate=jwt();const out=await api.adoptMfaSession({access_token:candidate,refresh_token:'MUST-NOT-BE-STORED'});
 assert.equal(out.level,'aal2');assert.equal(api.sessionLevel(),'aal2');
 const verification=calls.find(c=>c.url.endsWith('/auth/v1/user'));
 assert.equal(verification.auth,'Bearer '+candidate);
 await api.request('/rest/v1/osr_probe',{auth:true});
 assert.equal(calls.at(-1).auth,'Bearer '+candidate);
 assert.ok(api.sessionExpiresAt()>Date.now());
 assert.ok(!Object.values(api).some(v=>v==='MUST-NOT-BE-STORED'));
});
test('AAL1, wrong subject, expired candidate do not replace original session',async()=>{
 for(const changes of [{aal:'aal1'},{sub:'other-user'},{exp:1}]){
  const {api,calls}=fixture();await api.login('fixture@example.invalid','fake');
  await assert.rejects(api.adoptMfaSession({access_token:jwt(changes)}));
  assert.equal(api.sessionLevel(),'aal1');
  await api.request('/rest/v1/osr_probe',{auth:true});
  assert.equal(calls.at(-1).auth,'Bearer original-AAL1-token');
 }
});
test('server rejected candidate never replaces token',async()=>{
 const {api,calls}=fixture({authUser:'other-user'});await api.login('fixture@example.invalid','fake');
 await assert.rejects(api.adoptMfaSession({access_token:jwt()}),/불일치/);
 assert.equal(api.sessionLevel(),'aal1');
 await api.request('/rest/v1/osr_probe',{auth:true});
 assert.equal(calls.at(-1).auth,'Bearer original-AAL1-token');
});
test('logout during pending MFA verification prevents session resurrection',async()=>{
 const {api,setUserGate}=fixture();await api.login('fixture@example.invalid','fake');
 const gate=defer();setUserGate(gate);
 const pending=api.adoptMfaSession({access_token:jwt()});
 api.clear();gate.resolve(response({id:user}));
 await assert.rejects(pending,/종료/);
 assert.equal(api.sessionLevel(),null);assert.equal(api.sessionExpiresAt(),0);
});
test('clear during slow password login prevents stale login resurrection',async()=>{
 const {api,setLoginGate}=fixture();const gate=defer();setLoginGate(gate);
 const pending=api.login('fixture@example.invalid','fake');
 api.clear();gate.resolve(response({access_token:'old-token',expires_in:3600,user:{id:user}}));
 await assert.rejects(pending,/변경/);
 assert.equal(api.sessionLevel(),null);
});
test('late unauthorized response from old token cannot clear newer AAL2 token',async()=>{
 const slow=defer();const {api,calls,events}=fixture({restHandler:async(url)=>url.endsWith('/old-request')?slow.promise:response([])});
 await api.login('fixture@example.invalid','fake');
 const old=api.request('/rest/v1/old-request',{auth:true});
 const updated=jwt();await api.adoptMfaSession({access_token:updated});
 slow.resolve(response({},401));
 await assert.rejects(old);
 assert.equal(api.sessionLevel(),'aal2');
 assert.equal(events.includes('osr-session-expired'),false);
 await api.request('/rest/v1/osr_probe',{auth:true});
 assert.equal(calls.at(-1).auth,'Bearer '+updated);
});
test('late success response from previous token is ignored after handoff',async()=>{
 const slow=defer();const {api}=fixture({restHandler:async(url)=>url.endsWith('/old-request')?slow.promise:response([])});
 await api.login('fixture@example.invalid','fake');
 const old=api.request('/rest/v1/old-request',{auth:true});
 await api.adoptMfaSession({access_token:jwt()});
 slow.resolve(response([{sensitive:'stale'}]));
 await assert.rejects(old,/인증 상태/);
 assert.equal(api.sessionLevel(),'aal2');
});
test('explicit logout clears current AAL2 credentials and metadata',async()=>{
 const {api}=fixture();await api.login('fixture@example.invalid','fake');
 await api.adoptMfaSession({access_token:jwt()});
 await api.logout();assert.equal(api.sessionLevel(),null);assert.equal(api.sessionExpiresAt(),0);
 await assert.rejects(api.request('/rest/v1/osr_probe',{auth:true}),/만료/);
});

function sdkFixture(token, {aal='aal2',verified=token}={}) {
 return {mfa:{
  async challenge({factorId}){assert.equal(factorId,'new-factor');return {data:{id:'challenge'},error:null}},
  async verify({factorId,challengeId,code}){
    assert.deepEqual({factorId,challengeId,code},{factorId:'new-factor',challengeId:'challenge',code:'012345'});
    return {data:{access_token:verified},error:null};
  },
  async getAuthenticatorAssuranceLevel(){return {data:{currentLevel:aal,nextLevel:'aal2'},error:null}}
 }};
}
test('SDK MFA bridge adopts validated AAL2 into the existing CMS REST client',async()=>{
 const {api,calls}=fixture();await api.login('fixture@example.invalid','fake');
 const candidate=jwt(),flow=createCmsMfaFlow(api,sdkFixture(candidate));
 assert.equal(await flow.verify('new-factor','012345'),'aal2');
 assert.equal(api.sessionLevel(),'aal2');
 await api.request('/rest/v1/osr_probe',{auth:true});
 assert.equal(calls.at(-1).auth,'Bearer '+candidate);
});
test('SDK MFA bridge fails when candidate lacks AAL2 and leaves AAL1 unchanged',async()=>{
 const {api}=fixture();await api.login('fixture@example.invalid','fake');
 const flow=createCmsMfaFlow(api,sdkFixture(jwt({aal:'aal1'})));
 await assert.rejects(flow.verify('new-factor','012345'),/인증 수준/);
 assert.equal(api.sessionLevel(),'aal1');
});
test('SDK MFA bridge refuses obsolete login generation after re-login',async()=>{
 const {api}=fixture();await api.login('fixture@example.invalid','fake');
 const flow=createCmsMfaFlow(api,sdkFixture(jwt()));
 api.clear();
 await api.login('fixture@example.invalid','fake');
 await assert.rejects(flow.verify('new-factor','012345'),/세션이 변경/);
 assert.equal(api.sessionLevel(),'aal1');
});
test('SDK MFA bridge declines AAL1 assurance even with a candidate token',async()=>{
 const {api}=fixture();await api.login('fixture@example.invalid','fake');
 const flow=createCmsMfaFlow(api,sdkFixture(jwt(),{aal:'aal1'}));
 await assert.rejects(flow.verify('new-factor','012345'),/수준 확인 실패/);
 assert.equal(api.sessionLevel(),'aal1');
});
test('SDK MFA bridge requires an existing CMS login',()=>{
 const {api}=fixture();
 assert.throws(()=>createCmsMfaFlow(api,sdkFixture(jwt())),/활성 관리자 세션/);
});

test('production MFA pilot switches remain disabled until explicit rollout',()=>{
 const settings={window:{}};
 vm.runInNewContext(fs.readFileSync(new URL('../cms/config.js',import.meta.url),'utf8'),settings);
 assert.equal(settings.window.OSR_CMS.mfaEnabled,false);
 assert.equal(settings.window.OSR_CMS.mfaEnrollmentRequired,false);
 assert.ok(Object.isFrozen(settings.window.OSR_CMS));
});

test('local token clears synchronously while remote logout is still pending',async()=>{
 const {api,calls,setLogoutGate}=fixture();await api.login('fixture@example.invalid','fake');
 const pending=defer();setLogoutGate(pending);
 const logout=api.logout();
 assert.equal(api.sessionLevel(),null);
 assert.equal(api.sessionExpiresAt(),0);
 await assert.rejects(api.request('/rest/v1/osr_probe',{auth:true}),/만료/);
 assert.equal(calls.filter(c=>c.url.endsWith('/auth/v1/logout')).length,1);
 pending.resolve({ok:true,status:204});
 await logout;
 assert.equal(api.sessionLevel(),null);
});
test('late remote logout cannot clear a newer successful login',async()=>{
 const {api,calls,setLogoutGate}=fixture();await api.login('fixture@example.invalid','fake');
 const pending=defer();setLogoutGate(pending);
 const logout=api.logout();
 await api.login('fixture@example.invalid','fake');
 assert.equal(api.sessionLevel(),'aal1');
 pending.resolve({ok:true,status:204});
 await logout;
 await api.request('/rest/v1/osr_probe',{auth:true});
 assert.equal(calls.at(-1).auth,'Bearer original-AAL1-token');
 assert.equal(api.sessionLevel(),'aal1');
});
test('failed remote logout keeps local bearer invalidated',async()=>{
 const {api,setLogoutGate}=fixture();await api.login('fixture@example.invalid','fake');
 const pending=defer();setLogoutGate(pending);
 const logout=api.logout();
 assert.equal(api.sessionLevel(),null);
 pending.resolve({ok:false,status:503});
 await assert.rejects(logout,/로그아웃/);
 assert.equal(api.sessionLevel(),null);
});
test('older concurrent login cannot win over a newer in-flight login',async()=>{
 const {api,calls,setLoginQueue}=fixture();
 const first=defer(),second=defer();setLoginQueue([first,second]);
 const old=api.login('old@example.invalid','fake');
 const newer=api.login('new@example.invalid','fake');
 first.resolve(response({access_token:'stale-owner-token',expires_in:3600,user:{id:user}}));
 await assert.rejects(old,/로그인 중 인증 상태/);
 assert.equal(api.sessionLevel(),null);
 second.resolve(response({access_token:'new-owner-token',expires_in:3600,user:{id:user}}));
 await newer;
 await api.request('/rest/v1/osr_probe',{auth:true});
 assert.equal(calls.at(-1).auth,'Bearer new-owner-token');
});
test('old response body cannot be returned after MFA token handoff',async()=>{
 const deferredBody=defer();
 const {api}=fixture({restHandler:async(url)=>{
  if(url.endsWith('/delayed-body'))return {ok:true,status:200,text:()=>deferredBody.promise};
  return response([]);
 }});
 await api.login('fixture@example.invalid','fake');
 const old=api.request('/rest/v1/delayed-body',{auth:true});
 // Allow fetch() to complete but leave response.text() pending.
 for(let i=0;i<3;i++)await Promise.resolve();
 await api.adoptMfaSession({access_token:jwt()});
 deferredBody.resolve('[{"sensitive":"old"}]');
 await assert.rejects(old,/응답 처리 중 인증 상태/);
 assert.equal(api.sessionLevel(),'aal2');
});
