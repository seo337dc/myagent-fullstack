"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { useDeleteProject, useUpdateProject } from "@/hooks/useProjects";
import type { Project } from "@/types/api";

// 프로젝트 설정 패널: 이름·지침 수정, 보관, 삭제
export function ProjectSettings({ project, onClose }: { project: Project; onClose: () => void }) {
  const router = useRouter();
  const update = useUpdateProject(project.id);
  const remove = useDeleteProject();
  const [name, setName] = useState(project.name);
  const [instructions, setInstructions] = useState(project.instructions);
  const error = (update.error ?? remove.error) as Error | null;
  const dirty = name.trim() !== project.name || instructions.trim() !== project.instructions;

  const save = () =>
    update.mutate({ name: name.trim(), instructions: instructions.trim() }, { onSuccess: onClose });

  const archive = () =>
    update.mutate({ archived: !project.archived }, { onSuccess: onClose });

  const del = () => {
    if (!window.confirm(`“${project.name}” 프로젝트와 그 대화를 삭제할까요? 기억은 지워지지 않아요.`)) return;
    remove.mutate(project.id, { onSuccess: () => router.push("/") });
  };

  return (
    <div className="fixed inset-0 z-20 flex justify-end bg-black/20" onClick={onClose}>
      <div className="flex h-full w-full max-w-md flex-col gap-4 bg-white p-5 shadow-xl" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between">
          <h2 className="font-semibold">프로젝트 설정</h2>
          <button onClick={onClose} aria-label="닫기" className="text-neutral-400">✕</button>
        </div>

        <label className="flex flex-col gap-1 text-sm">
          <span className="font-medium">이름</span>
          <input value={name} onChange={(e) => setName(e.target.value)} maxLength={60}
            className="rounded-lg border border-neutral-200 px-3 py-2 outline-none focus:border-neutral-400" />
        </label>

        <label className="flex flex-col gap-1 text-sm">
          <span className="font-medium">지침 (instructions)</span>
          <span className="text-xs text-neutral-400">이 프로젝트의 대화에서만 AI가 따르는 규칙이에요. 예: “답은 항상 표로 정리”</span>
          <textarea value={instructions} onChange={(e) => setInstructions(e.target.value)} maxLength={4000} rows={8}
            className="resize-none rounded-lg border border-neutral-200 px-3 py-2 outline-none focus:border-neutral-400" />
          <span className="self-end text-xs text-neutral-400">{instructions.length.toLocaleString()} / 4,000</span>
        </label>

        {error && <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error.message}</p>}

        <button onClick={save} disabled={!dirty || !name.trim() || update.isPending}
          className="rounded-lg bg-neutral-900 py-2 text-sm text-white disabled:bg-neutral-300">
          저장
        </button>

        <div className="mt-auto flex flex-col gap-2 border-t border-neutral-100 pt-4">
          <button onClick={archive} disabled={update.isPending} className="rounded-lg border border-neutral-200 py-2 text-sm">
            {project.archived ? "보관 해제" : "보관하기 (읽기 전용으로)"}
          </button>
          <button onClick={del} disabled={remove.isPending} className="rounded-lg border border-red-200 py-2 text-sm text-red-600">
            삭제
          </button>
        </div>
      </div>
    </div>
  );
}
