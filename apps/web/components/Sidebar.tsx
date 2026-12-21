"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import { useCreateProject, useProjects } from "@/hooks/useProjects";

// 왼쪽 메뉴. *는 2단계 진행 중
export function Sidebar() {
  const path = usePathname();
  const item = "block rounded-lg px-3 py-2 text-sm";
  const link = (href: string, label: string) => (
    <Link key={href} href={href} className={`${item} truncate ${path === href ? "bg-neutral-100 font-medium" : "hover:bg-neutral-50"}`}>
      {label}
    </Link>
  );
  return (
    <aside className="hidden w-56 shrink-0 flex-col gap-1 border-r border-neutral-200 bg-white p-3 md:flex">
      <div className="mb-4 px-3 py-2 text-base font-bold">◎ MyAgent</div>
      {link("/home", "🏠 홈")}
      {link("/", "💬 대화")}
      {link("/memory", "🧠 기억")}
      {link("/tasks", "⏰ 예약 작업")}
      {link("/skills", "🧩 스킬")}
      {link("/p", "📄 페이지")}
      <div className="my-2 border-t border-neutral-100" />
      <ProjectList link={link} />
      <p className="mt-auto px-3 text-xs text-neutral-400">* 2단계</p>
    </aside>
  );
}

// F2: 프로젝트 목록 + 새 프로젝트 (이름 입력 → Enter → 만들고 이동)
function ProjectList({ link }: { link: (href: string, label: string) => React.ReactNode }) {
  const router = useRouter();
  const projects = useProjects();
  const create = useCreateProject();
  const [adding, setAdding] = useState(false);
  const [name, setName] = useState("");

  const submit = () => {
    const n = name.trim();
    if (!n || create.isPending) return;
    create.mutate({ name: n }, {
      onSuccess: (p) => {
        setAdding(false);
        setName("");
        router.push(`/projects/${p.id}`);
      },
    });
  };

  return (
    <div className="flex min-h-0 flex-col gap-1">
      <div className="flex items-center justify-between px-3 py-1 text-xs font-medium text-neutral-500">
        <span>📁 프로젝트</span>
        <button onClick={() => setAdding((v) => !v)} aria-label="새 프로젝트" className="rounded px-1 text-base leading-none hover:bg-neutral-100">+</button>
      </div>
      {adding && (
        <input
          autoFocus
          value={name}
          maxLength={60}
          onChange={(e) => setName(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.nativeEvent.isComposing) submit();
            if (e.key === "Escape") setAdding(false);
          }}
          placeholder="프로젝트 이름 + Enter"
          className="mx-1 rounded-lg border border-neutral-200 px-2 py-1.5 text-sm outline-none focus:border-neutral-400"
        />
      )}
      {create.isError && <p className="px-3 text-xs text-red-600">{(create.error as Error).message}</p>}
      <div className="flex min-h-0 flex-col gap-0.5 overflow-y-auto">
        {projects.isPending && <p className="px-3 text-xs text-neutral-400">불러오는 중…</p>}
        {projects.data?.length === 0 && !adding && <p className="px-3 text-xs text-neutral-400">아직 없어요. +로 만들어 보세요.</p>}
        {projects.data?.map((p) => link(`/projects/${p.id}`, p.name))}
      </div>
    </div>
  );
}
