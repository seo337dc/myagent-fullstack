import Markdown from "react-markdown";
import type { TextBlock } from "@/types/blocks";

// F5-02: 마크다운 일부(굵게, 목록, 링크)
export function TextBlockView({ block }: { block: TextBlock }) {
  return (
    <div className="prose-chat max-w-[85%] rounded-2xl rounded-tl-md bg-white px-4 py-2.5 text-[15px] leading-relaxed text-neutral-900 shadow-sm">
      <Markdown>{block.text}</Markdown>
    </div>
  );
}
