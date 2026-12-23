// F11 갱신 주기 선택지 (서버 허용 범위 15분~1440분, null = 자동 갱신 끔)
export const REFRESH_OPTIONS: { label: string; value: number | null }[] = [
  { label: "15분마다", value: 15 },
  { label: "30분마다", value: 30 },
  { label: "1시간마다", value: 60 },
  { label: "3시간마다", value: 180 },
  { label: "하루마다", value: 1440 },
  { label: "자동 갱신 끔", value: null },
];

export function refreshLabel(min: number | null) {
  if (!min) return "자동 갱신 끔";
  return REFRESH_OPTIONS.find((o) => o.value === min)?.label ?? (min % 60 === 0 ? `${min / 60}시간마다` : `${min}분마다`);
}
