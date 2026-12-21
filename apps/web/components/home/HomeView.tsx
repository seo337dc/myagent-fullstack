"use client";

import { useState } from "react";
import { useCreatePanel, usePanels } from "@/hooks/usePanels";
import { PanelCard } from "./PanelCard";
import { REFRESH_OPTIONS } from "./refresh";

// F11 /home: 패널 카드 그리드 + 새 패널 폼
export function HomeView() {
  const { data, isLoading, isError, error, refetch } = usePanels();
  const [adding, setAdding] = useState(false);
  return (
    <div className="mx-auto flex h-full w-full max-w-5xl flex-col gap-4 overflow-y-auto p-4 md:p-8">
      <div className="flex items-center gap-2">
        <h1 className="text-xl font-bold">홈</h1>
        <button onClick={() => setAdding((v) => !v)} className="ml-auto rounded-lg bg-neutral-900 px-3 py-1.5 text-sm text-white">
          {adding ? "닫기" : "+ 새 패널"}
        </button>
      </div>
      <p className="text-xs text-neutral-500">대화창에서 “서울 날씨 패널 30분마다 만들어 줘”라고 말해도 돼요. 정한 주기마다 에이전트가 값을 새로 채워요.</p>
      {adding && <PanelForm onDone={() => setAdding(false)} />}
      {isLoading && <p className="text-sm text-neutral-500">불러오는 중…</p>}
      {isError && (
        <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error.message} <button onClick={() => refetch()} className="ml-2 underline">다시 시도</button>
        </div>
      )}
      {data?.length === 0 && !adding && (
        <p className="rounded-xl border border-dashed border-neutral-300 p-8 text-center text-sm text-neutral-500">아직 패널이 없어요. + 새 패널로 만들어 보세요.</p>
      )}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {data?.map((p) => <PanelCard key={p.id} panel={p} />)}
      </div>
    </div>
  );
}

function PanelForm({ onDone }: { onDone: () => void }) {
  const create = useCreatePanel();
  const [title, setTitle] = useState("");
  const [prompt, setPrompt] = useState("");
  const [every, setEvery] = useState<string>("60");
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !prompt.trim()) return;
    create.mutate(
      { title: title.trim(), prompt: prompt.trim(), refresh_minutes: every ? Number(every) : null },
      { onSuccess: onDone },
    );
  };
  const field = "rounded-lg border border-neutral-200 px-3 py-2 text-sm outline-none focus:border-neutral-400";
  return (
    <form onSubmit={submit} className="flex flex-col gap-2 rounded-2xl border border-neutral-200 bg-white p-4">
      <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={60} placeholder="제목 (예: 서울 날씨)" className={field} />
      <textarea value={prompt} onChange={(e) => setPrompt(e.target.value)} maxLength={1000} rows={2}
        placeholder="에이전트에게 물을 질문 (예: 서울 지금 날씨와 기온)" className={field} />
      <div className="flex items-center gap-2">
        <select value={every} onChange={(e) => setEvery(e.target.value)} className={field}>
          {REFRESH_OPTIONS.map((o) => <option key={o.label} value={o.value ?? ""}>{o.label}</option>)}
        </select>
        <button disabled={create.isPending || !title.trim() || !prompt.trim()}
          className="ml-auto rounded-lg bg-neutral-900 px-4 py-2 text-sm text-white disabled:opacity-40">
          {create.isPending ? "만드는 중…" : "만들기"}
        </button>
      </div>
      {create.isError && <p className="text-xs text-red-600">{(create.error as Error).message}</p>}
    </form>
  );
}
