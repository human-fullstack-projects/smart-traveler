import { useEffect, useRef } from 'react';
import { splitRecommendation } from '../recommendationFormat';

// "**굵게**"는 <strong>, "[글자](#/주소)"는 사이트 안 링크로 바꾸고 줄바꿈은 그대로 둔다.
// 링크는 #/로 시작하는 사이트 안 주소만 허용한다 (휴먼 추천 코스 안내).
function renderContent(content) {
  return content.split(/(\*\*[^*]+\*\*|\[[^\]\n]+\]\(#\/[^)\s]*\))/g).map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={index}>{part.slice(2, -2)}</strong>;
    }
    const link = part.match(/^\[([^\]\n]+)\]\((#\/[^)\s]*)\)$/);
    if (link) return <a key={index} href={link[2]}>{link[1]}</a>;
    return part;
  });
}

export default function ChatMessages({ messages, busy }) {
  const end = useRef(null);
  const questionRef = useRef(null);
  const lastMessage = messages.at(-1);
  const lastUserIndex = messages.reduce((acc, item, index) => item.role === 'USER' ? index : acc, -1);
  // 답변이 막 도착했으면 방금 보낸 질문의 시작 부분이 보이도록, 아직 작성 중이면 맨 아래로 스크롤한다.
  useEffect(() => {
    if (!busy && lastMessage?.role !== 'USER') questionRef.current?.scrollIntoView({ block: 'start' });
    else end.current?.scrollIntoView({ block: 'end' });
  }, [messages.length, busy]);

  return (
    <div className="cb-messages" aria-live="polite">
      {messages.length === 0 && !busy && (
        <p className="cb-status">어떤 여행을 계획하고 있는지 이야기해 주세요.</p>
      )}
      {messages.map((item, index) => {
        // 추천 메시지는 일정 부분을 빼고, 일정은 오른쪽 패널에 정리했다는 알림을 강조해 보여준다
        const isPlan = Boolean(item.recommendation);
        const text = isPlan ? splitRecommendation(item.content).chatText : item.content;
        return (
          <div
            key={item.id}
            ref={index === lastUserIndex ? questionRef : null}
            className={item.role === 'USER' ? 'cb-msg user' : 'cb-msg bot'}
          >
            <span className="ac-visually-hidden">{item.role === 'USER' ? '나: ' : '플래너: '}</span>
            {renderContent(text)}
            {isPlan && <p className="cb-plan-notice">📋 추천하는 일정은 오른쪽 화면에 정리해 두었어요.</p>}
          </div>
        );
      })}
      {busy && <div className="cb-msg bot cb-typing" role="status">답변을 작성하고 있어요…</div>}
      <div ref={end} />
    </div>
  );
}
