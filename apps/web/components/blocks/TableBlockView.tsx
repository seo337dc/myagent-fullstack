import type { TableBlock } from "@/types/blocks";

// F5-03: 가로 스크롤 표, 링크 셀(http로 시작) 지원
export function TableBlockView({ block }: { block: TableBlock }) {
  return (
    <div className="w-full max-w-[85%] overflow-hidden rounded-2xl border border-neutral-200 bg-white shadow-sm">
      <div className="border-b border-neutral-100 px-4 py-2.5 text-sm font-semibold">{block.title}</div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-neutral-50 text-left text-neutral-500">
            <tr>
              {block.columns.map((c) => (
                <th key={c} className="whitespace-nowrap px-4 py-2 font-medium">{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {block.rows.map((row, i) => (
              <tr key={i} className="border-t border-neutral-100">
                {row.map((cell, j) => (
                  <td key={j} className="whitespace-nowrap px-4 py-2">
                    {/^https?:\/\//.test(cell) ? (
                      <a href={cell} target="_blank" rel="noreferrer" className="text-blue-600 underline">열기</a>
                    ) : (
                      cell
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
