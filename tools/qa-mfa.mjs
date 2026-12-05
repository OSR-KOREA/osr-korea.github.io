import test from "node:test";
import assert from "node:assert/strict";
import {createMfaFlow} from "./mfa-flow.mjs";
const ok=data=>({data,error:null});
function fixture(overrides={}) {
 const calls=[];
 const mfa={
 listFactors:async()=>ok({totp:[]}),
 enroll:async args=>{calls.push(args);return ok({id:"fixture",totp:{secret:"FAKE"}})},
 challenge:async args=>{calls.push(args);return ok({id:"challenge"})},
 verify:async args=>{calls.push(args);return ok({})},
 getAuthenticatorAssuranceLevel:async()=>ok({currentLevel:"aal2"}),
 unenroll:async args=>{calls.push(args);return ok({id:args.factorId})},
 ...overrides};
 return {flow:createMfaFlow({mfa}),calls};
}
test("list factors",async()=>assert.deepEqual(await fixture().flow.factors(),{totp:[]}));
test("enroll TOTP",async()=>{const {flow,calls}=fixture();assert.equal((await flow.enroll()).id,"fixture");assert.equal(calls[0].factorType,"totp")});
test("challenge and verify",async()=>{const {flow,calls}=fixture();assert.equal(await flow.verify("fixture","012345"),"aal2");assert.deepEqual(calls[1],{factorId:"fixture",challengeId:"challenge",code:"012345"})});
test("invalid code no request",async()=>{const {flow,calls}=fixture();await assert.rejects(flow.verify("fixture","123"),/6자리/);assert.equal(calls.length,0)});
test("challenge failure",async()=>await assert.rejects(fixture({challenge:async()=>({error:new Error("fixture")})}).flow.verify("fixture","123456"),/추가 인증 요청 실패/));
test("OTP rejection",async()=>await assert.rejects(fixture({verify:async()=>({error:new Error("fixture")})}).flow.verify("fixture","123456"),/추가 인증 요청 실패/));
test("AAL1 rejected",async()=>await assert.rejects(fixture({getAuthenticatorAssuranceLevel:async()=>ok({currentLevel:"aal1"})}).flow.verify("fixture","123456"),/수준 확인 실패/));
test("concurrent enrollment blocked",async()=>{let release;const {flow}=fixture({enroll:()=>new Promise(r=>{release=r})});const first=flow.enroll();await assert.rejects(flow.enroll(),/처리 중/);release(ok({id:"fixture"}));await first});
test("discard only nominated unverified factor",async()=>{const {flow,calls}=fixture();const out=await flow.discardUnverified("new-factor");assert.equal(out.id,"new-factor");assert.deepEqual(calls[0],{factorId:"new-factor"});});
test("discard refuses empty factor",async()=>{const {flow,calls}=fixture();await assert.rejects(flow.discardUnverified(""),/인증수단/);assert.equal(calls.length,0)});
test("discard propagates server failure",async()=>await assert.rejects(fixture({unenroll:async()=>({error:new Error("fixture")})}).flow.discardUnverified("new-factor"),/추가 인증 요청 실패/));
