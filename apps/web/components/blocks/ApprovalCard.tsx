import type { ApprovalBlock, ApprovalStatus } from "@/types/blocks";

// 카드가 부모 상태(hook)와 대화하는 통로 (props로 내려줌)
export type ApprovalCtx = {
  decisions: Record<string, ApprovalStatus>; // 이번 세션에서 내린 결정
  busy: boolean; // 다른 답변이 진행 중이면 버튼 잠금 (동시 답변 1개)
  onDecide: (approvalId: string, decision: "approve" | "reject") => void;
};

const LABEL: Record<ApprovalStatus, string> = { pending: "승인 대기", approved: "✅ 승인함", rejected: "🚫 거절함", expired: "⌛ 만료됨" };

// F6: 사람 승인이 필요한 작업 카드
export function ApprovalCard({ block, ctx }: { block: ApprovalBlock; ctx?: ApprovalCtx }) {
  const status = ctx?.decisions[block.approval_id] ?? block.status;
  const pending = status === "pending";
  return (
    <div className={`w-full max-w-[85%] rounded-2xl border bg-white p-4 shadow-sm ${pending ? "border-amber-300" : "border-neutral-200"}`}>
      <div className="flex items-center justify-between">
        <span className="text-sm font-semibold">🔐 승인이 필요해요 · {block.tool}</span>
        <span className={`text-xs ${pending ? "text-amber-600" : "text-neutral-500"}`}>{LABEL[status]}</span>
      </div>
      <p className="mt-2 text-sm">{block.summary}</p>
      {Object.keys(block.details).length > 0 && (
        <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 rounded-xl bg-neutral-50 p-3 text-xs">
          {Object.entries(block.details).map(([k, v]) => (
            <div key={k} className="contents">
              <dt className="text-neutral-500">{k}</dt>
              <dd className="whitespace-pre-wrap break-words">{v}</dd>
            </div>
          ))}
        </dl>
      )}
      {pending && (
        <div className="mt-3 flex gap-2">
          <button
            disabled={!ctx || ctx.busy}
            onClick={() => ctx?.onDecide(block.approval_id, "approve")}
            className="rounded-lg bg-neutral-900 px-3 py-1.5 text-sm text-white disabled:opacity-40"
          >
            승인
          </button>
          <button
            disabled={!ctx || ctx.busy}
            onClick={() => ctx?.onDecide(block.approval_id, "reject")}
            className="rounded-lg border border-neutral-300 px-3 py-1.5 text-sm disabled:opacity-40"
          >
            거절
          </button>
        </div>
      )}
    </div>
  );
}
