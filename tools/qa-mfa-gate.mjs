import test from "node:test";
import assert from "node:assert/strict";
import {chooseMfaGate} from "./mfa-gate.mjs";

const flow=(currentLevel,nextLevel,totp=[])=>({
  assurance:async()=>({currentLevel,nextLevel}),
  factors:async()=>({totp})
});
const factor={id:"verified-fixture",status:"verified",factor_type:"totp"};

test("no verified factor retains legacy mode during opt-in rollout",async()=>{
  assert.deepEqual(await chooseMfaGate(flow("aal1","aal1")),{kind:"legacy",level:"aal1"});
});
test("enrollment explicitly required for no-factor user",async()=>{
  assert.deepEqual(await chooseMfaGate(flow("aal1","aal1"),{enrollmentRequired:true}),{kind:"enroll",level:"aal1"});
});
test("AAL2 session is ready",async()=>{
  assert.deepEqual(await chooseMfaGate(flow("aal2","aal2")),{kind:"ready",level:"aal2"});
});
test("registered verified TOTP requires challenge even with opt-in rollout",async()=>{
  assert.deepEqual(await chooseMfaGate(flow("aal1","aal2",[factor])),{kind:"challenge",factorId:"verified-fixture"});
});
test("unverified factor cannot bypass challenge",async()=>{
  const state=await chooseMfaGate(flow("aal1","aal2",[{...factor,status:"unverified"}]));
  assert.equal(state.kind,"blocked");
  assert.equal(state.reason,"registered-factor-unavailable");
});
test("missing list factors is blocked",async()=>{
  assert.equal((await chooseMfaGate({assurance:async()=>({currentLevel:"aal1",nextLevel:"aal2"}),factors:async()=>({})})).kind,"blocked");
});
test("phone-only factor cannot bypass unsupported challenge",async()=>{
  assert.equal((await chooseMfaGate(flow("aal1","aal2",[{...factor,factor_type:"phone"}]))).kind,"blocked");
});
test("AAL2 with stale next AAL1 blocked",async()=>{
  assert.deepEqual(await chooseMfaGate(flow("aal2","aal1")),{kind:"blocked",reason:"stale-session"});
});
test("invalid assurance payload blocked",async()=>{
  assert.deepEqual(await chooseMfaGate({assurance:async()=>({currentLevel:"aal1"})}),{kind:"blocked",reason:"invalid-assurance"});
});
test("unknown assurance level blocked",async()=>{
  assert.equal((await chooseMfaGate(flow("aal0","aal1"))).kind,"blocked");
});
test("assurance error fails closed",async()=>{
  assert.deepEqual(await chooseMfaGate({assurance:async()=>{throw Error("network")}}),{kind:"blocked",reason:"auth-check-failed"});
});
test("factor read error fails closed",async()=>{
  assert.deepEqual(await chooseMfaGate({assurance:async()=>({currentLevel:"aal1",nextLevel:"aal2"}),factors:async()=>{throw Error("network")}}),{kind:"blocked",reason:"auth-check-failed"});
});
test("already aborted request never reads assurance",async()=>{
  const ctl=new AbortController();ctl.abort();
  let calls=0;
  const state=await chooseMfaGate({assurance:async()=>{calls++}},{signal:ctl.signal});
  assert.deepEqual(state,{kind:"blocked",reason:"cancelled"});
  assert.equal(calls,0);
});
test("abort during assurance prevents stale success",async()=>{
  const ctl=new AbortController();
  let resolve;
  const pending=chooseMfaGate({assurance:()=>new Promise(r=>resolve=r)},{signal:ctl.signal});
  ctl.abort();
  resolve({currentLevel:"aal2",nextLevel:"aal2"});
  assert.deepEqual(await pending,{kind:"blocked",reason:"cancelled"});
});
test("abort during factors prevents stale challenge",async()=>{
  const ctl=new AbortController();
  let resolve;
  const pending=chooseMfaGate({
    assurance:async()=>({currentLevel:"aal1",nextLevel:"aal2"}),
    factors:()=>new Promise(r=>resolve=r)
  },{signal:ctl.signal});
  for(let i=0;i<10&&!resolve;i++)await Promise.resolve();
  assert.equal(typeof resolve,"function");
  ctl.abort();resolve({totp:[factor]});
  assert.deepEqual(await pending,{kind:"blocked",reason:"cancelled"});
});

test("two verified MFA factors offer a choice for lost primary device",async()=>{
  const second={id:"backup-fixture",status:"verified",factor_type:"totp"};
  const decision=await chooseMfaGate(flow("aal1","aal2",[factor,second]));
  assert.equal(decision.kind,"challenge");
  assert.equal(decision.factorId,"verified-fixture");
  assert.deepEqual(decision.factorIds,["verified-fixture","backup-fixture"]);
});
test("duplicate factor IDs are collapsed to one challenge",async()=>{
  const state=await chooseMfaGate(flow("aal1","aal2",[factor,{...factor}]));
  assert.deepEqual(state,{kind:"challenge",factorId:"verified-fixture"});
});
test("unverified backup factor is never offered as login alternative",async()=>{
  const state=await chooseMfaGate(flow("aal1","aal2",[factor,{id:"backup",status:"unverified",factor_type:"totp"}]));
  assert.deepEqual(state,{kind:"challenge",factorId:"verified-fixture"});
});
test("unexpected excess factor list fails closed",async()=>{
  const factors=Array.from({length:11},(_,i)=>({id:"factor-"+i,status:"verified",factor_type:"totp"}));
  const state=await chooseMfaGate(flow("aal1","aal2",factors));
  assert.equal(state.kind,"blocked");
});
