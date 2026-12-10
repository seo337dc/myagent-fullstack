import type { LinksBlock } from "@/types/blocks";

// F5-05 (P1): 링크 카드 묶음
export function LinksBlockView({ block }: { block: LinksBlock }) {
  return (
    <div className="flex max-w-[85%] flex-wrap gap-2">
      {block.items.map((it) => (
        <a key={it.url} href={it.url} target="_blank" rel="noreferrer"
           className="rounded-xl border border-neutral-200 bg-white px-3 py-2 text-sm shadow-sm hover:bg-neutral-50">
          🔗 {it.label}
        </a>
      ))}
    </div>
  );
}
