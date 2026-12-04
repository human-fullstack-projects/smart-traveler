// 오른쪽 추천 일정 패널. 대화창에서 뺀 '추천하는 일정'을 보기 좋게 정리해 보여준다.
// course: 보여줄 코스({ num, region, days }), saved: 저장된 코스를 보여주는 중인지 여부
export default function ChatPlanPanel({ course, saved }) {
  return (
    <aside className="cb-plan" aria-label="추천 일정">
      <div className="cb-plan-head">추천하는 일정</div>
      {course ? (
        <div className="cb-plan-body">
          {/* 저장하기를 누르면 저장한 코스로 바뀌었음을 알린다 */}
          {saved && <p className="cb-plan-saved">저장한 일정이에요.</p>}
          <p className="cb-plan-region">{course.num}번 · {course.region}</p>
          <ol className="cb-plan-days">
            {course.days.map((day, index) => {
              // "1일차 장소1, 장소2" -> 라벨(1일차)과 장소 목록으로 나눠 표시
              const space = day.indexOf(' ');
              const label = space > 0 ? day.slice(0, space) : day;
              const places = space > 0 ? day.slice(space + 1) : '';
              return (
                <li key={index}>
                  <span className="cb-plan-day">{label}</span>
                  <span className="cb-plan-places">{places}</span>
                </li>
              );
            })}
          </ol>
        </div>
      ) : (
        <p className="cb-plan-empty">여행 조건을 입력하면 추천 일정이 여기에 표시됩니다.</p>
      )}
    </aside>
  );
}
