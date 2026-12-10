// S1 왼쪽 메뉴. 기억 페이지(S2)는 다음 단계, *는 2단계
export function Sidebar() {
  const item = "block rounded-lg px-3 py-2 text-sm";
  return (
    <aside className="hidden w-56 shrink-0 flex-col gap-1 border-r border-neutral-200 bg-white p-3 md:flex">
      <div className="mb-4 px-3 py-2 text-base font-bold">◎ MyAgent</div>
      <a href="/" className={`${item} bg-neutral-100 font-medium`}>💬 대화</a>
      <span className={`${item} text-neutral-400`}>🧠 기억 (다음 단계)</span>
      <span className={`${item} text-neutral-400`}>⏰ 예약 작업*</span>
      <div className="my-2 border-t border-neutral-100" />
      <span className={`${item} text-neutral-400`}>📁 프로젝트*</span>
      <p className="mt-auto px-3 text-xs text-neutral-400">* 2단계</p>
    </aside>
  );
}
