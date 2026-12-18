"use client";

import { useState } from "react";
import type { ScheduleType, TaskCreate } from "@/types/api";
import { useCreateTask } from "@/hooks/useTasks";

const input = "rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm outline-none focus:border-neutral-500";

// 새 예약 작업 폼. once는 datetime-local(서울 시간) → +09:00 ISO로 보낸다
export function TaskForm({ onDone }: { onDone: () => void }) {
  const create = useCreateTask();
  const [name, setName] = useState("");
  const [prompt, setPrompt] = useState("");
  const [type, setType] = useState<ScheduleType>("daily");
  const [runAt, setRunAt] = useState("");
  const [minutes, setMinutes] = useState(60);
  const [time, setTime] = useState("09:00");

  const body = (): TaskCreate | null => {
    const base = { name: name.trim(), prompt: prompt.trim(), schedule_type: type };
    if (!base.name || !base.prompt) return null;
    if (type === "once") return runAt ? { ...base, run_at: `${runAt}:00+09:00` } : null;
    if (type === "interval") return minutes >= 1 ? { ...base, interval_minutes: minutes } : null;
    return time ? { ...base, daily_time: time } : null;
  };
  const b = body();

  return (
    <form
      className="flex flex-col gap-3 rounded-xl border border-neutral-200 bg-white p-4"
      onSubmit={(e) => { e.preventDefault(); if (b) create.mutate(b, { onSuccess: onDone }); }}
    >
      <input className={input} value={name} maxLength={60} onChange={(e) => setName(e.target.value)} placeholder="작업 이름 (예: 아침 뉴스 요약)" />
      <textarea className={input} rows={3} value={prompt} maxLength={2000} onChange={(e) => setPrompt(e.target.value)} placeholder="시간이 되면 에이전트가 할 일" />
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <select className={input} value={type} onChange={(e) => setType(e.target.value as ScheduleType)}>
          <option value="daily">매일</option>
          <option value="interval">간격마다</option>
          <option value="once">한 번</option>
        </select>
        {type === "daily" && <input className={input} type="time" value={time} onChange={(e) => setTime(e.target.value)} />}
        {type === "interval" && (
          <label className="flex items-center gap-1">
            <input className={`${input} w-24`} type="number" min={1} value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} /> 분마다
          </label>
        )}
        {type === "once" && <input className={input} type="datetime-local" value={runAt} onChange={(e) => setRunAt(e.target.value)} />}
        <span className="text-xs text-neutral-500">(서울 시간)</span>
      </div>
      {create.isError && <p className="text-sm text-red-600">{(create.error as Error).message}</p>}
      <div className="flex justify-end gap-2">
        <button type="button" onClick={onDone} className="rounded-lg px-3 py-1.5 text-sm hover:bg-neutral-100">취소</button>
        <button type="submit" disabled={!b || create.isPending} className="rounded-lg bg-neutral-900 px-3 py-1.5 text-sm text-white disabled:opacity-40">
          {create.isPending ? "만드는 중…" : "만들기"}
        </button>
      </div>
    </form>
  );
}
