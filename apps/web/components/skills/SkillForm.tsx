"use client";

import { useState } from "react";
import type { Skill } from "@/types/api";
import { useCreateSkill, useUpdateSkill } from "@/hooks/useSkills";

const input = "rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm outline-none focus:border-neutral-500";

// 스킬 만들기/고치기 폼. skill이 있으면 수정(PATCH), 없으면 생성(POST)
export function SkillForm({ skill, onDone }: { skill?: Skill; onDone: () => void }) {
  const create = useCreateSkill();
  const update = useUpdateSkill();
  const [name, setName] = useState(skill?.name ?? "");
  const [description, setDescription] = useState(skill?.description ?? "");
  const [content, setContent] = useState(skill?.content ?? "");
  const m = skill ? update : create;
  const ok = name.trim() && description.trim() && content.trim();

  const submit = () => {
    const body = { name: name.trim(), description: description.trim(), content: content.trim() };
    if (skill) update.mutate({ id: skill.id, body }, { onSuccess: onDone });
    else create.mutate(body, { onSuccess: onDone });
  };

  return (
    <form className="flex flex-col gap-3 rounded-xl border border-neutral-200 bg-white p-4" onSubmit={(e) => { e.preventDefault(); if (ok) submit(); }}>
      <input className={input} value={name} maxLength={60} onChange={(e) => setName(e.target.value)} placeholder="스킬 이름 (예: 코드 리뷰 방식)" />
      <input className={input} value={description} maxLength={300} onChange={(e) => setDescription(e.target.value)} placeholder="언제 쓰나요? (예: 코드 리뷰를 부탁받았을 때)" />
      <textarea className={input} rows={5} value={content} maxLength={4000} onChange={(e) => setContent(e.target.value)} placeholder="따라야 할 방법 (단계·규칙)" />
      {m.isError && <p className="text-sm text-red-600">{(m.error as Error).message}</p>}
      <div className="flex justify-end gap-2">
        <button type="button" onClick={onDone} className="rounded-lg px-3 py-1.5 text-sm hover:bg-neutral-100">취소</button>
        <button type="submit" disabled={!ok || m.isPending} className="rounded-lg bg-neutral-900 px-3 py-1.5 text-sm text-white disabled:opacity-40">
          {m.isPending ? "저장 중…" : "저장"}
        </button>
      </div>
    </form>
  );
}
