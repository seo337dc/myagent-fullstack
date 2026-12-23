import type { ApprovalBlock, Block } from "./blocks";

// SSE 이벤트 8종 (approval_request 추가 S2-4, browser_progress 추가 S3-3) (API 명세 A3)
export type ChatEvent =
  | { event: "tool_start"; data: { id: string; name: string; input_summary: string } }
  | { event: "tool_result"; data: { id: string; status: "success" | "error"; summary: string } }
  | { event: "text_delta"; data: { block_index: number; text: string } }
  | { event: "block"; data: { block_index: number; block: Block } }
  | { event: "approval_request"; data: { block_index: number; block: ApprovalBlock } }
  | { event: "browser_progress"; data: { id: string; step: number; kind: string; description: string; url?: string; screenshot?: string } }
  | { event: "done"; data: { message_id: string; status: "complete" | "stopped" | "partial" } }
  | { event: "error"; data: { code: string; message: string; retryable: boolean } };
