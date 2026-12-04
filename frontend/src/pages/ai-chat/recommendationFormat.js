// ai-server가 보낸 추천 메시지에서 '추천하는 일정' 부분을 분리한다.
// - courses: 오른쪽 패널에 보여줄 코스별 일정 목록 [{ num, region, days: ["1일차 ...", ...] }]
// - chatText: 일정을 뺀, 대화창에 남길 텍스트
export function splitRecommendation(content) {
  const courses = [];
  const chatLines = [];
  let current = null;   // 지금 읽고 있는 코스
  let inDetail = false; // '[추천하는 일정]' 상세 블록 안인지 여부

  for (const line of content.split('\n')) {
    // "· 1번 일정 제주특별자치도 제주시" 형태 -> 새 코스 시작
    const head = line.match(/^·\s*(\d+)번 일정\s*(.*)$/);
    if (head) {
      current = { num: Number(head[1]), region: head[2].trim(), days: [] };
      courses.push(current);
      continue;
    }
    // 상세 일정 블록은 안내문이 다시 나오기 전까지 대화창에서 제외한다
    if (line.startsWith('[추천하는 일정]')) { inDetail = true; continue; }
    if (inDetail) {
      if (line.startsWith('여행 일정 추천')) inDetail = false; // 안내문부터 다시 대화창에 담는다
      else continue;
    }
    // "1일차 ..." 처럼 일차로 시작하는 줄은 코스 일정이므로 패널로 보낸다
    if (current && /^\d+일차/.test(line)) { current.days.push(line); continue; }
    chatLines.push(line);
  }

  // 일정을 빼면서 생긴 빈 줄이 겹치지 않게 정리한다
  const chatText = chatLines.join('\n').replace(/\n{3,}/g, '\n\n').trim();
  return { courses, chatText };
}
