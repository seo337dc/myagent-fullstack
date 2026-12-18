"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createProject, deleteProject, getProject, getProjects, updateProject } from "@/lib/api";
import type { ProjectCreate, ProjectUpdate } from "@/types/api";

// F2: 사이드바 목록 (보관 안 된 것만, 최근 대화순)
export function useProjects() {
  return useQuery({ queryKey: ["projects"], queryFn: () => getProjects(false), select: (d) => d.items });
}

export function useProject(id: string) {
  return useQuery({ queryKey: ["projects", id], queryFn: () => getProject(id), retry: false });
}

// 생성·수정·삭제 뒤엔 ["projects"]로 시작하는 캐시를 모두 다시 불러온다
export function useCreateProject() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: ProjectCreate) => createProject(body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["projects"] }),
  });
}

export function useUpdateProject(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: ProjectUpdate) => updateProject(id, body),
    onSuccess: (p) => {
      qc.setQueryData(["projects", id], p);
      qc.invalidateQueries({ queryKey: ["projects"] });
    },
  });
}

export function useDeleteProject() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => deleteProject(id),
    onSuccess: (_, id) => {
      qc.removeQueries({ queryKey: ["chat", "messages", id] });
      qc.removeQueries({ queryKey: ["projects", id] });
      qc.invalidateQueries({ queryKey: ["projects"] });
    },
  });
}
