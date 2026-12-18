"use client";

import { useState } from "react";
import { useSkills } from "@/hooks/useSkills";
import { SkillForm } from "./SkillForm";
import { SkillItem } from "./SkillItem";

// F9 스킬 화면: 가르친 방법 목록 + 새로 만들기. 질문과 비슷한 스킬이 자동으로 적용돼요.
export function SkillView() {
  const { data, isLoading, isError, error, refetch } = useSkills();
  const [adding, setAdding] = useState(false);

  return (
    <div className="mx-auto flex h-full w-full max-w-3xl flex-col gap-4 overflow-y-auto p-4 md:p-8">
      <div className="flex items-center gap-3">
        <h1 className="text-xl font-bold">스킬</h1>
        <button onClick={() => setAdding((v) => !v)} className="ml-auto rounded-lg bg-neutral-900 px-3 py-1.5 text-sm text-white">+ 새 스킬</button>
      </div>
      <p className="text-xs text-neutral-500">대화창에서 “이 방법을 스킬로 저장해줘”라고 말해도 만들어져요. 질문과 ‘언제’ 설명이 비슷하면 자동으로 적용돼요.</p>
      {adding && <SkillForm onDone={() => setAdding(false)} />}
      {isLoading && <p className="text-sm text-neutral-500">불러오는 중…</p>}
      {isError && (
        <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error.message} <button onClick={() => refetch()} className="ml-2 underline">다시 시도</button>
        </div>
      )}
      {data?.length === 0 && !adding && (
        <p className="rounded-xl border border-dashed border-neutral-300 p-8 text-center text-sm text-neutral-500">저장한 스킬이 없어요.</p>
      )}
      <ul className="flex flex-col gap-3">{data?.map((s) => <SkillItem key={s.id} skill={s} />)}</ul>
    </div>
  );
}
