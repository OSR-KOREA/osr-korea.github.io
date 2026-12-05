import test from 'node:test';
import assert from 'node:assert/strict';
import {createCmsRestMfaFlow} from './mfa-rest-flow.mjs';
const factor='11111111-1111-4111-8111-111111111111',existing='22222222-2222-4222-8222-222222222222';
function fixture({verified=false,missingFactors=false,rejectVerify=false}={}){
 const calls=[],state={generation:1,level:'aal1',factors:verified?[{id:existing,status:'verified',factor_type:'totp'}]:[],adoptions:0};
 const cms={
  sessionGeneration:()=>state.generation,
  sessionLevel:()=>state.level,
  async request(path,{method='GET',data,auth}={}){
   calls.push({path,method,data,auth});
   if(!auth)throw Error('MFA REST request must be authenticated');
   if(path==='/auth/v1/user')return missingFactors?{}:{factors:state.factors};
   if(path==='/auth/v1/factors'&&method==='POST'){
     state.factors.push({id:factor,status:'unverified',factor_type:'totp'});
     return {id:factor,type:'totp',totp:{secret:'FAKE-SECRET',qr_code:'<svg xmlns="http://www.w3.org/2000/svg"></svg>'}};
   }
   if(path==='/auth/v1/factors/'+factor&&method==='DELETE'){
    state.factors=state.factors.filter(f=>f.id!==factor);return {id:factor};
   }
   if(path==='/auth/v1/factors/'+existing&&method==='DELETE')throw Error('deleted pre-existing verified factor');
   if(path.endsWith('/challenge'))return {id:'fake-challenge'};
   if(path.endsWith('/verify')){
     if(rejectVerify)throw Error('OTP rejected');
     assert.equal(data.challenge_id,'fake-challenge');assert.equal(data.code,'012345');
     return {access_token:'FAKE-AAL2',expires_in:3600};
   }
   throw Error('unhandled '+path);
  },
  async adoptMfaSession(session,{expectedGeneration}={}){
   assert.equal(expectedGeneration,state.generation);
   assert.equal(session.access_token,'FAKE-AAL2');
   state.adoptions++;state.level='aal2';state.generation++;return {level:'aal2'};
  }
 };
 return {cms,calls,state};
}
test('factor absence uses AAL1 without another SDK session',async()=>{
 const {cms}=fixture();const f=createCmsRestMfaFlow(cms);
 assert.deepEqual(await f.assurance(),{currentLevel:'aal1',nextLevel:'aal1'});
 assert.deepEqual(await f.factors(),{all:[],totp:[],phone:[],webauthn:[]});
});
test('verified factor requires next-level AAL2',async()=>{
 const {cms}=fixture({verified:true});const f=createCmsRestMfaFlow(cms);
 assert.deepEqual(await f.assurance(),{currentLevel:'aal1',nextLevel:'aal2'});
 assert.equal((await f.factors()).totp[0].id,existing);
});
test('enroll uses same CMS bearer request and can clean only its own factor',async()=>{
 const {cms,calls,state}=fixture({verified:true});const f=createCmsRestMfaFlow(cms);
 const enrolled=await f.enroll();
 assert.equal(enrolled.id,factor);
 assert.deepEqual(calls[0],{path:'/auth/v1/factors',method:'POST',data:{factor_type:'totp',friendly_name:'OSR 관리자'},auth:true});
 await assert.rejects(f.discardUnverified(existing),/이번 등록/);
 await f.discardUnverified(factor);
 assert.ok(state.factors.some(x=>x.id===existing));
 assert.ok(!state.factors.some(x=>x.id===factor));
 assert.ok(calls.some(x=>x.path==='/auth/v1/factors/'+factor&&x.method==='DELETE'));
});
test('verified TOTP challenge upgrades the single CMS token via adopter',async()=>{
 const {cms,calls,state}=fixture({verified:true});const f=createCmsRestMfaFlow(cms);
 assert.equal(await f.verify(existing,'012345'),'aal2');
 assert.equal(state.level,'aal2');assert.equal(state.adoptions,1);
 assert.deepEqual(calls.filter(x=>x.path.includes('/factors/'+existing)).map(x=>[x.method,x.path]),[
  ['POST','/auth/v1/factors/'+existing+'/challenge'],
  ['POST','/auth/v1/factors/'+existing+'/verify']]);
});
test('unverified newly enrolled factor can verify and is not cleaned afterward',async()=>{
 const {cms,state}=fixture();const f=createCmsRestMfaFlow(cms);
 await f.enroll();assert.equal(await f.verify(factor,'012345'),'aal2');
 assert.equal(state.adoptions,1);
 await assert.rejects(f.discardUnverified(factor),/이번 등록/);
});
test('unverified existing factor cannot be challenged by caller',async()=>{
 const {cms}=fixture();const f=createCmsRestMfaFlow(cms);
 await assert.rejects(f.verify(existing,'012345'),/검증된 TOTP/);
});
test('malformed OTP rejected before issuing challenge',async()=>{
 const {cms,calls}=fixture({verified:true});const f=createCmsRestMfaFlow(cms);
 await assert.rejects(f.verify(existing,'12345'),/6자리/);
 assert.equal(calls.length,0);
});
test('MFA server verification failure never calls token adopter',async()=>{
 const {cms,state}=fixture({verified:true,rejectVerify:true});const f=createCmsRestMfaFlow(cms);
 await assert.rejects(f.verify(existing,'012345'),/OTP rejected/);
 assert.equal(state.adoptions,0);assert.equal(state.level,'aal1');
});
test('session switch between initial login and MFA rejects before request',async()=>{
 const {cms,state,calls}=fixture({verified:true});const f=createCmsRestMfaFlow(cms);
 state.generation++;
 await assert.rejects(f.assurance(),/종료/);
 await assert.rejects(f.enroll(),/종료/);
 assert.equal(calls.length,0);
});
test('invalid factor metadata refuses opt-in login',async()=>{
 const {cms}=fixture({missingFactors:true});const f=createCmsRestMfaFlow(cms);
 await assert.rejects(f.assurance(),/조회 응답 오류/);
});
test('no active login cannot build MFA adapter',()=>{
 const {cms,state}=fixture();state.level=null;
 assert.throws(()=>createCmsRestMfaFlow(cms),/활성 CMS/);
});
