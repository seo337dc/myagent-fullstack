// 입력 문장에 따라 명세서(A3)대로 SSE 이벤트 순서를 흉내 냄
import type { Block } from "@/types/blocks";

export type Step =
  | { kind: "tool"; name: string; input: string; result: string; ms: number; fail?: boolean }
  | { kind: "text"; text: string }
  | { kind: "block"; block: Block }
  | { kind: "approval"; tool: string; summary: string; details: Record<string, string> }
  | { kind: "error"; code: string; message: string };

export function pickScenario(text: string): Step[] {
  if (text.includes("메일")) {
    return [
      { kind: "text", text: "메일을 쓸 준비가 됐어요. 보내기 전에 확인해 주세요." },
      { kind: "approval", tool: "send_email", summary: "hello@example.com 에게 메일 보내기", details: { "받는 사람": "hello@example.com", "제목": "안녕하세요", "본문": "가짜 서버에서 만든 메일이에요." } },
    ];
  }
  if (text.includes("날씨")) {
    return [
      { kind: "tool", name: "web_search", input: "서울 주말 날씨", result: "검색 완료 (5건)", ms: 1200 },
      { kind: "text", text: "토요일은 **맑고** 일요일은 흐려요. (가짜 데이터)" },
      { kind: "block", block: { type: "table", title: "주말 날씨", columns: ["요일", "날씨", "기온"], rows: [["토", "맑음", "18°"], ["일", "흐림", "16°"]] } },
    ];
  }
  if (text.includes("요약")) {
    return [
      { kind: "tool", name: "web_fetch", input: "문서 읽기", result: "페이지 1개 읽음", ms: 900 },
      { kind: "text", text: "핵심만 정리했어요." },
      { kind: "block", block: { type: "summary", title: "요약 예시", markdown: "## 핵심\n- 첫째 요점\n- 둘째 요점\n- 셋째 요점\n\n## 다음 할 일\n1. 확인하기\n2. 정리하기\n3. 공유하기" } },
    ];
  }
  if (text.includes("기억")) {
    return [
      { kind: "tool", name: "memory_write", input: text, result: "기억했어요", ms: 500 },
      { kind: "text", text: "알겠어요, 기억해 둘게요." },
    ];
  }
  if (text.includes("실패")) {
    return [
      { kind: "tool", name: "web_search", input: text, result: "시간 초과 (30초)", ms: 800, fail: true },
      { kind: "text", text: "검색이 실패해서 알고 있는 범위에서 답할게요." },
    ];
  }
  if (text.includes("에러")) {
    return [{ kind: "text", text: "답변을 만들다가" }, { kind: "error", code: "LLM_ERROR", message: "AI 응답 중 오류가 났어요." }];
  }
  return [
    {
      kind: "text",
      text: `"${text}"라고 하셨네요. 지금은 가짜 서버라 정해진 답만 해요. **날씨**, **메일**, **요약**, **기억**, **실패**, **에러**가 들어간 문장을 보내 보세요.`,
    },
  ];
}
