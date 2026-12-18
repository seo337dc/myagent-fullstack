// F5 블록: type으로 구분되는 discriminated union (나중에 api.gen.ts로 교체)
export type TextBlock = { type: "text"; text: string };
export type TableBlock = { type: "table"; title: string; columns: string[]; rows: string[][] };
export type SummaryBlock = { type: "summary"; title: string; markdown: string };
export type LinksBlock = { type: "links"; items: { url: string; label: string; image_url?: string }[] };
// F6 승인 카드 (서버가 만든다, LLM 아님)
export type ApprovalStatus = "pending" | "approved" | "rejected";
export type ApprovalBlock = { type: "approval"; approval_id: string; tool: string; summary: string; details: Record<string, string>; status: ApprovalStatus };
export type Block = TextBlock | TableBlock | SummaryBlock | LinksBlock | ApprovalBlock;
