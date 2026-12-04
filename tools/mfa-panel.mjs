// Prototype only: not loaded by production administrator pages.
export function mountMfaPanel(root,flow,{onVerified=()=>{},onCancel=()=>{}}={}){
 const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n};
 let generation=0,disposed=false;
 const heading=el("h2","관리자 추가 인증");
 const status=el("p");status.setAttribute("role","status");
 const body=el("div");
 root.replaceChildren(heading,status,body);
 function reset(){generation++;body.replaceChildren();status.textContent="";}
 function dispose(){if(disposed)return;disposed=true;reset();root.replaceChildren();}
 function button(text,fn){const b=el("button",text);b.type="button";b.onclick=fn;return b}
 function cancel(){dispose();onCancel()}
 function otp(factorId){
  const form=el("form"),label=el("label","6자리 인증번호"),input=el("input");
  input.type="text";input.inputMode="numeric";input.autocomplete="one-time-code";input.maxLength=6;input.required=true;input.pattern="[0-9]{6}";label.append(input);
  const submit=el("button","인증 확인");submit.type="submit";
  form.append(label,submit,button("취소",cancel));body.append(form);
  form.onsubmit=async ev=>{ev.preventDefault();if(submit.disabled||disposed)return;const g=generation;submit.disabled=true;try{await flow.verify(factorId,input.value);if(!disposed&&g===generation){dispose();onVerified()}}catch{if(!disposed&&g===generation){status.textContent="추가 인증에 실패했습니다. 다시 시도하세요.";input.value="";input.focus()}}finally{submit.disabled=false}};
 }
 async function enroll(){
  reset();const g=generation;body.append(button("취소",cancel));status.textContent="인증수단 등록 요청 중";
  try{const data=await flow.enroll();if(disposed||g!==generation)return;
   if(!data?.id||typeof data.totp?.secret!=="string")throw Error("invalid enrollment");
   body.replaceChildren();status.textContent="인증 앱에 등록키를 입력한 후 인증번호를 확인하세요.";
   const secret=el("code",data.totp.secret);body.append(el("p","수동 등록키"),secret);otp(data.id);
  }catch{if(!disposed&&g===generation){status.textContent="인증수단 등록에 실패했습니다.";body.replaceChildren(button("다시 시도",enroll),button("취소",cancel))}}
 }
 function challenge(id){if(disposed)return;reset();otp(id)}
 body.append(button("인증 앱 등록",enroll),button("취소",cancel));
 return Object.freeze({dispose,challenge});
}
