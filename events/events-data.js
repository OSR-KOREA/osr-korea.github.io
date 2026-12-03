/* OSR 행사 실적 게시판: 확인된 행사만 추가합니다.
   각 항목: { id, title, date:"YYYY-MM-DD", endDate:"YYYY-MM-DD" (선택),
   category, location, organizer, audience, summary,
   photos:[{src,alt,caption}], links:[{href,label}] }
   공개 동의와 저작권을 확인한 사진·자료만 등록합니다.
   상대 경로는 events/index.html 기준입니다. */
window.OSR_EVENTS = [];
