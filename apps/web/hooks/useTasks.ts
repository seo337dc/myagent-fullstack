"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createTask, deleteTask, getTaskRuns, getTasks, runTaskNow, updateTask } from "@/lib/api";
import type { TaskCreate, TaskUpdate } from "@/types/api";

// F8: 목록은 15초마다 다시 불러와서 next_run_at·상태가 따라가게 한다 (polling)
export function useTasks() {
  return useQuery({ queryKey: ["tasks"], queryFn: getTasks, select: (d) => d.items, refetchInterval: 15_000 });
}

export function useTaskRuns(id: string, enabled: boolean) {
  return useQuery({ queryKey: ["tasks", id, "runs"], queryFn: () => getTaskRuns(id), select: (d) => d.items, enabled });
}

// 변경 뒤엔 ["tasks"]로 시작하는 캐시(목록+실행 기록)를 모두 다시 불러온다
function useInvalidating<V, R>(fn: (v: V) => Promise<R>) {
  const qc = useQueryClient();
  return useMutation({ mutationFn: fn, onSuccess: () => qc.invalidateQueries({ queryKey: ["tasks"] }) });
}

export const useCreateTask = () => useInvalidating((b: TaskCreate) => createTask(b));
export const useUpdateTask = () => useInvalidating(({ id, body }: { id: string; body: TaskUpdate }) => updateTask(id, body));
export const useDeleteTask = () => useInvalidating((id: string) => deleteTask(id));
export const useRunTask = () => useInvalidating((id: string) => runTaskNow(id));
