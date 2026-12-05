// Prototype only: not loaded by production administrator pages.
// Do not log, persist, or transmit QR/secret data to third-party services.
export function mountMfaPanel(root, flow, {onVerified=()=>{}, onCancel=()=>{}, onCleanupError=()=>{}}={}) {
 const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 let generation=0, disposed=false, factorId="", verificationAttempted=false, verifying=false, verifiedChoices=[], pendingEnroll=null, cancelInProgress=false;
 const cleanupRequested=new Set();
 const heading=el("h2","관리자 추가 인증");
 const status=el("p");status.setAttribute("role","status");
 const body=el("div");
 root.replaceChildren(heading,status,body);
 function reset(){generation++;body.replaceChildren();status.textContent="";}
 function dispose(verified=false){
  if(disposed)return Promise.resolve();
  const id=factorId;
  disposed=true;
  reset();
  root.replaceChildren();
  // External disposal (logout/timeout) attempts cleanup but cannot guarantee server completion.
  // Explicit user cancellation awaits cleanup before ending the CMS session.
  return !verified&&id?cleanup(id):Promise.resolve();
 }
 function button(text,fn){const b=el("button",text);b.type="button";b.onclick=fn;return b;}
 async function cleanup(id) {
  if(typeof id!=="string"||!id||cleanupRequested.has(id))return;
  cleanupRequested.add(id);
  // An uncertain verification response might have already activated the factor:
  // never auto-remove it. Require explicit recovery in that situation.
  if(verificationAttempted){onCleanupError("인증 결과 확인 후 수동 정리 필요");return;}
  try{await flow.discardUnverified(id);}
  catch{onCleanupError("미검증 인증수단 정리 실패");}
 }
 async function cancel(){
  if(disposed||cancelInProgress)return;
  if(verifying){status.textContent="인증 확인 중에는 취소할 수 없습니다.";return;}
  cancelInProgress=true;
  // A pending enrollment may create a server factor after the user clicks Cancel.
  // Keep the CMS bearer valid until the enrollment response is cleaned up.
  if(pendingEnroll){
   status.textContent="등록 취소 중입니다. 서버 등록 결과를 확인하고 있습니다.";
   body.replaceChildren();
   await pendingEnroll;
  }
  await dispose();
  onCancel();
 }
 function safeQrCode(svg){
  if(typeof svg!=="string"||svg.length>120000)return null;
  try {
   const xml=new DOMParser().parseFromString(svg,"image/svg+xml");
   const svgRoot=xml.documentElement;
   if(svgRoot.localName!=="svg"||svgRoot.namespaceURI!=="http://www.w3.org/2000/svg")return null;
   const allowedTags=new Set(["svg","g","path","rect","circle","polygon","polyline","line"]);
   const allowedAttrs=new Set(["xmlns","width","height","viewBox","version","fill","stroke","stroke-width","x","y","d","transform","points","r","cx","cy","x1","x2","y1","y2","rx","ry","fill-rule","clip-rule","opacity"]);
   const nodes=[svgRoot,...svgRoot.querySelectorAll("*")];
   if(nodes.length>10000)return null;
   for(const node of nodes){
    if(!allowedTags.has(node.localName))return null;
    for(const a of node.attributes){
     if(!allowedAttrs.has(a.name)||/url\s*\(|[<>]/i.test(a.value))return null;
    }
   }
   return "data:image/svg+xml;charset=utf-8,"+encodeURIComponent(new XMLSerializer().serializeToString(svgRoot));
  }catch{return null;}
 }
 function otp(id){
  const form=el("form"),label=el("label","6자리 인증번호"),input=el("input");
  input.type="text";input.inputMode="numeric";input.autocomplete="one-time-code";
  input.maxLength=6;input.required=true;input.pattern="[0-9]{6}";label.append(input);
  const submit=el("button","인증 확인");submit.type="submit";
  const cancelButton=button("취소",cancel);
  const changeButton=verifiedChoices.length>1?button("다른 인증 앱 선택",()=>chooseVerifiedFactors(verifiedChoices)):null;
  form.append(label,submit);
  if(changeButton)form.append(changeButton);
  form.append(cancelButton);body.append(form);input.focus();
  form.onsubmit=async ev=>{
   ev.preventDefault();
   if(submit.disabled||disposed)return;
   const g=generation;
   verifying=true;verificationAttempted=true;
   submit.disabled=true;cancelButton.disabled=true;
   if(changeButton)changeButton.disabled=true;
   try{
    await flow.verify(id,input.value);
    if(!disposed&&g===generation){dispose(true);onVerified();}
   }catch{
    if(!disposed&&g===generation){
     status.textContent="추가 인증에 실패했습니다. 다시 시도하세요.";
     input.value="";input.focus();
    }
   }finally{
    verifying=false;
    if(!disposed&&g===generation){submit.disabled=false;cancelButton.disabled=false;
     if(changeButton)changeButton.disabled=false;}
   }
  };
 }
 async function enroll(){
  if(disposed||cancelInProgress)return;
  reset();const g=generation;factorId="";verificationAttempted=false;
  body.append(button("취소",cancel));
  status.textContent="인증수단 등록 요청 중";
  try{
   const data=await flow.enroll();
   if(disposed||g!==generation||cancelInProgress){
    if(data?.id)await cleanup(data.id);
    return;
   }
   if(typeof data?.id!=="string"||!data.id||typeof data.totp?.secret!=="string"){
    if(data?.id)await cleanup(data.id);
    throw Error("invalid enrollment");
   }
   factorId=data.id;
   body.replaceChildren();
   status.textContent="인증 앱에 QR코드 또는 수동 등록키를 추가한 후 인증번호를 입력하세요.";
   const qr=safeQrCode(data.totp.qr_code);
   if(qr){
    const img=el("img");img.src=qr;img.alt="인증 앱 등록용 QR코드";img.width=192;img.height=192;img.style.maxWidth="100%";img.style.height="auto";
    body.append(img);
   }
   const key=el("code",data.totp.secret);key.style.display="block";key.style.overflowWrap="anywhere";key.style.wordBreak="break-word";
   body.append(el("p","수동 등록키"),key);
   otp(factorId);
  }catch{
   if(!disposed&&g===generation&&!cancelInProgress){
    status.textContent="인증수단 등록에 실패했습니다.";
    body.replaceChildren(button("다시 시도",startEnrollment),button("취소",cancel));
   }
  }
 }
 function startEnrollment(){
  if(disposed||cancelInProgress||pendingEnroll)return pendingEnroll||Promise.resolve();
  const work=enroll();
  pendingEnroll=work;
  void work.finally(()=>{if(pendingEnroll===work)pendingEnroll=null;});
  return work;
 }
 function challenge(id){if(disposed||verifying||typeof id!=="string"||!id)return;reset();factorId="";verificationAttempted=false;otp(id);}
 function chooseVerifiedFactors(ids){
  if(disposed||verifying||factorId||!Array.isArray(ids))return;
  const unique=[...new Set(ids.filter(id=>typeof id==="string"&&id.length>0))];
  if(unique.length<2||unique.length>10)return;
  verifiedChoices=unique;
  reset();
  status.textContent="등록한 인증 앱 중 사용할 기기를 선택하세요.";
  for(const [index,id] of unique.entries()){
   body.append(button("인증 앱 "+(index+1),()=>{if(disposed||verifying)return;reset();otp(id);}));
  }
  body.append(button("취소",cancel));
 }
 body.append(button("인증 앱 등록",startEnrollment),button("취소",cancel));
 return Object.freeze({dispose:()=>dispose(),challenge,chooseVerifiedFactors,startEnrollment});
}
