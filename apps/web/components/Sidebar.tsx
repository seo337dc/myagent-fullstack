"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

// 왼쪽 메뉴. *는 2단계
export function Sidebar() {
  const path = usePathname();
  const item = "block rounded-lg px-3 py-2 text-sm";
  const link = (href: string, label: string) => (
    <Link href={href} className={`${item} ${path === href ? "bg-neutral-100 font-medium" : "hover:bg-neutral-50"}`}>
      {label}
    </Link>
  );
  return (
    <aside className="hidden w-56 shrink-0 flex-col gap-1 border-r border-neutral-200 bg-white p-3 md:flex">
      <div className="mb-4 px-3 py-2 text-base font-bold">◎ MyAgent</div>
      {link("/", "💬 대화")}
      {link("/memory", "🧠 기억")}
      <span className={`${item} text-neutral-400`}>⏰ 예약 작업*</span>
      <div className="my-2 border-t border-neutral-100" />
      <span className={`${item} text-neutral-400`}>📁 프로젝트*</span>
      <p className="mt-auto px-3 text-xs text-neutral-400">* 2단계</p>
    </aside>
  );
}
