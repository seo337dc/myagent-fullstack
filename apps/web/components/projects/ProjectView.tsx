"use client";

import Link from "next/link";
import { useState } from "react";
import { ChatView } from "@/components/chat/ChatView";
import { useProject, useUpdateProject } from "@/hooks/useProjects";
import { ProjectSettings } from "./ProjectSettings";

// F2: 프로젝트 = 자기 대화 + 지침. 채팅 화면은 메인 대화의 ChatView를 그대로 재사용
export function ProjectView({ id }: { id: string }) {
  const project = useProject(id);
  const update = useUpdateProject(id);
  const [open, setOpen] = useState(false);

  if (project.isPending) return <p className="m-auto text-sm text-neutral-400">프로젝트를 불러오는 중…</p>;
  if (project.isError || !project.data)
    return (
      <div className="m-auto text-center text-sm text-neutral-500">
        <p>프로젝트를 찾을 수 없어요.</p>
        <Link href="/" className="mt-2 inline-block underline">메인 대화로</Link>
      </div>
    );

  const p = project.data;
  return (
    <>
      <ChatView
        projectId={p.id}
        title={`📁 ${p.name}${p.archived ? " (보관됨)" : ""}`}
        emptyHint={p.instructions ? `이 프로젝트의 지침\n“${p.instructions}”` : "이 프로젝트에서 무엇이든 물어보세요.\n⚙에서 지침을 정할 수 있어요."}
        headerRight={
          <button onClick={() => setOpen(true)} className="rounded-lg px-2 py-1 text-sm text-neutral-500 hover:bg-neutral-100" aria-label="프로젝트 설정">
            ⚙ 설정
          </button>
        }
        readOnly={
          p.archived ? (
            <div className="flex items-center gap-3 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
              <span>보관된 프로젝트예요. 읽기만 할 수 있어요.</span>
              <button onClick={() => update.mutate({ archived: false })} disabled={update.isPending}
                className="ml-auto rounded-lg bg-amber-600 px-3 py-1 text-white disabled:opacity-50">
                보관 해제
              </button>
            </div>
          ) : undefined
        }
      />
      {open && <ProjectSettings project={p} onClose={() => setOpen(false)} />}
    </>
  );
}
