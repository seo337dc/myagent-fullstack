import type { Message } from "@/types/api";
import { BlockRenderer } from "@/components/blocks/BlockRenderer";
import type { ApprovalCtx } from "@/components/blocks/ApprovalCard";
import { ToolCard } from "./ToolCard";

export function MessageItem({ message, approval }: { message: Message; approval?: ApprovalCtx }) {
  if (message.role === "user") {
    const text = message.blocks.map((b) => (b.type === "text" ? b.text : "")).join("\n");
    return (
      <div className="flex justify-end">
        <div className="max-w-[75%] whitespace-pre-wrap rounded-2xl rounded-tr-md bg-neutral-900 px-4 py-2.5 text-[15px] text-white">
          {text}
        </div>
      </div>
    );
  }

  const waiting = message.status === "streaming" && message.blocks.length === 0 && message.tool_calls.every((t) => t.status !== "running");
  return (
    <div className="flex flex-col items-start gap-2">
      {message.tool_calls.map((t) => (
        <ToolCard key={t.id} tool={t} />
      ))}
      {message.blocks.map((b, i) => (b ? <BlockRenderer key={i} block={b} approval={approval} /> : null))}
      {waiting && <TypingDots />}
      {message.status === "stopped" && <span className="text-xs text-neutral-400">중단됨</span>}
    </div>
  );
}

function TypingDots() {
  return (
    <div className="flex gap-1 rounded-2xl bg-white px-4 py-3 shadow-sm">
      {[0, 150, 300].map((d) => (
        <span key={d} className="h-1.5 w-1.5 animate-bounce rounded-full bg-neutral-400" style={{ animationDelay: `${d}ms` }} />
      ))}
    </div>
  );
}
