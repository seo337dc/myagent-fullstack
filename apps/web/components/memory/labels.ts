import type { Memory, MemoryCategory } from "@/types/api";

export const CATEGORY_LABEL: Record<MemoryCategory, string> = {
  profile: "프로필",
  preference: "선호",
  person: "사람",
  ongoing: "진행 중",
};

export const SOURCE_LABEL: Record<Memory["source"], string> = {
  auto: "자동",
  tool: "요청",
  manual: "직접 수정",
};

export function shortDate(iso: string) {
  const d = new Date(iso);
  return `${d.getMonth() + 1}/${d.getDate()}`;
}
