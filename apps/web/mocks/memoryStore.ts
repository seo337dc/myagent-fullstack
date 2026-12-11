import type { Memory, MemoryCategory } from "@/types/api";

// 가짜 서버용 기억 저장소 (서버 메모리, 재시작하면 초기화)
const now = Date.now();
const seed: [MemoryCategory, string][] = [
  ["profile", "프론트엔드 개발자 5년차, 백엔드(Python) 배우는 중"],
  ["preference", "답변은 한국어, 개발 용어는 영어 병기"],
  ["preference", "글보다 표·다이어그램을 선호"],
  ["ongoing", "개인 AI 에이전트 웹앱(MyAgent) MVP 만드는 중"],
];

const g = globalThis as unknown as { __memories?: Memory[] };
export const memories: Memory[] = (g.__memories ??= seed.map(([category, content], i) => {
  const t = new Date(now - (seed.length - i) * 3600_000).toISOString();
  return { id: `mem_${i + 1}`, category, content, source: "auto", score: null, created_at: t, updated_at: t };
}));

export function counts() {
  const c: Record<MemoryCategory, number> = { profile: 0, preference: 0, person: 0, ongoing: 0 };
  memories.forEach((m) => c[m.category]++);
  return c;
}
