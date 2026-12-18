import type { Block } from "@/types/blocks";
import { TextBlockView } from "./TextBlockView";
import { TableBlockView } from "./TableBlockView";
import { SummaryBlockView } from "./SummaryBlockView";
import { ApprovalCard, type ApprovalCtx } from "./ApprovalCard";
import { LinksBlockView } from "./LinksBlockView";
import { PageCard } from "./PageCard";

// type으로 렌더러 고르기. 모르는 type은 텍스트로 대체 (F5-06)
export function BlockRenderer({ block, approval }: { block: Block; approval?: ApprovalCtx }) {
  switch (block.type) {
    case "text":
      return <TextBlockView block={block} />;
    case "table":
      return <TableBlockView block={block} />;
    case "summary":
      return <SummaryBlockView block={block} />;
    case "links":
      return <LinksBlockView block={block} />;
    case "page":
      return <PageCard block={block} />;
    case "approval":
      return <ApprovalCard block={block} ctx={approval} />;
    default: {
      const unknown = block as { type?: string };
      return (
        <div className="rounded-2xl bg-white px-4 py-2.5 text-sm text-neutral-500 shadow-sm">
          [지원하지 않는 블록: {unknown.type ?? "?"}]
          <pre className="mt-1 whitespace-pre-wrap text-xs">{JSON.stringify(block, null, 2)}</pre>
        </div>
      );
    }
  }
}
