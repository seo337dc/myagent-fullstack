"use client";

import { useState } from "react";
import type { Skill } from "@/types/api";
import { useDeleteSkill, useUpdateSkill } from "@/hooks/useSkills";
import { SkillForm } from "./SkillForm";

// 스킬 한 줄: 켜기/끄기, 수정, 삭제. 꺼진 스킬은 자동으로 불러오지 않아요.
export function SkillItem({ skill }: { skill: Skill }) {
  const [editing, setEditing] = useState(false);
  const update = useUpdateSkill();
  const del = useDeleteSkill();
  const busy = update.isPending || del.isPending;
  const btn = "rounded-lg border border-neutral-200 px-2.5 py-1 text-xs hover:bg-neutral-50 disabled:opacity-50";
  const err = (update.error ?? del.error) as Error | null;

  if (editing) return <li><SkillForm skill={skill} onDone={() => setEditing(false)} /></li>;
  return (
    <li className={`rounded-xl border border-neutral-200 bg-white p-4 ${skill.enabled ? "" : "opacity-60"}`}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium">{skill.name}</span>
        <span className={`rounded-full px-2 py-0.5 text-xs ${skill.enabled ? "bg-green-50 text-green-700" : "bg-neutral-100 text-neutral-600"}`}>
          {skill.enabled ? "켜짐" : "꺼짐"}
        </span>
        <div className="ml-auto flex gap-1.5">
          <button disabled={busy} className={btn} onClick={() => update.mutate({ id: skill.id, body: { enabled: !skill.enabled } })}>
            {skill.enabled ? "끄기" : "켜기"}
          </button>
          <button disabled={busy} className={btn} onClick={() => setEditing(true)}>수정</button>
          <button
            disabled={busy}
            className={`${btn} text-red-600`}
            onClick={() => { if (window.confirm(`'${skill.name}' 스킬을 삭제할까요?`)) del.mutate(skill.id); }}
          >삭제</button>
        </div>
      </div>
      <p className="mt-1 text-sm text-neutral-600">언제: {skill.description}</p>
      <p className="mt-1 line-clamp-3 whitespace-pre-wrap text-sm text-neutral-800">{skill.content}</p>
      {err && <p className="mt-2 text-xs text-red-600">{err.message}</p>}
    </li>
  );
}
