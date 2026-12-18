"use client";

import { useState } from "react";
import { useTasks } from "@/hooks/useTasks";
import { TaskForm } from "./TaskForm";
import { TaskItem } from "./TaskItem";

// F8 예약 작업 화면: 목록 + 새로 만들기. 결과는 대화에 메시지로 저장돼요.
export function TaskView() {
  const { data, isLoading, isError, error, refetch } = useTasks();
  const [adding, setAdding] = useState(false);

  return (
    <div className="mx-auto flex h-full w-full max-w-3xl flex-col gap-4 overflow-y-auto p-4 md:p-8">
      <div className="flex items-center gap-3">
        <h1 className="text-xl font-bold">예약 작업</h1>
        <button onClick={() => setAdding((v) => !v)} className="ml-auto rounded-lg bg-neutral-900 px-3 py-1.5 text-sm text-white">+ 새 작업</button>
      </div>
      <p className="text-xs text-neutral-500">대화창에서 “매일 아침 9시에 …해줘”라고 말해도 만들어져요. 결과는 대화에 메시지로 남아요.</p>
      {adding && <TaskForm onDone={() => setAdding(false)} />}
      {isLoading && <p className="text-sm text-neutral-500">불러오는 중…</p>}
      {isError && (
        <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error.message} <button onClick={() => refetch()} className="ml-2 underline">다시 시도</button>
        </div>
      )}
      {data?.length === 0 && !adding && (
        <p className="rounded-xl border border-dashed border-neutral-300 p-8 text-center text-sm text-neutral-500">예약한 작업이 없어요.</p>
      )}
      <ul className="flex flex-col gap-3">{data?.map((t) => <TaskItem key={t.id} task={t} />)}</ul>
    </div>
  );
}
