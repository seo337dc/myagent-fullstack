"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createSkill, deleteSkill, getSkills, updateSkill } from "@/lib/api";
import type { SkillCreate, SkillUpdate } from "@/types/api";

// F9: 스킬 목록 (대화에서 skill_save로 만들어질 수 있어 15초마다 다시 불러옴)
export function useSkills() {
  return useQuery({ queryKey: ["skills"], queryFn: getSkills, select: (d) => d.items, refetchInterval: 15_000 });
}

function useInvalidating<V, R>(fn: (v: V) => Promise<R>) {
  const qc = useQueryClient();
  return useMutation({ mutationFn: fn, onSuccess: () => qc.invalidateQueries({ queryKey: ["skills"] }) });
}

export const useCreateSkill = () => useInvalidating((b: SkillCreate) => createSkill(b));
export const useUpdateSkill = () => useInvalidating(({ id, body }: { id: string; body: SkillUpdate }) => updateSkill(id, body));
export const useDeleteSkill = () => useInvalidating((id: string) => deleteSkill(id));
