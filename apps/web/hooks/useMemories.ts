"use client";

import { useInfiniteQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { deleteMemory, getMemories, updateMemory } from "@/lib/api";
import type { MemoryCategory, MemoryUpdate } from "@/types/api";

// A5: 필터·검색어가 queryKey에 들어가서 바뀌면 자동으로 다시 불러온다
export function useMemories(category: MemoryCategory | null, q: string) {
  const query = useInfiniteQuery({
    queryKey: ["memories", { category, q }],
    queryFn: ({ pageParam }) => getMemories({ category, q: q || undefined, before: pageParam }),
    initialPageParam: null as string | null,
    getNextPageParam: (last) => last.next_cursor,
  });
  const items = query.data?.pages.flatMap((p) => p.items) ?? [];
  const counts = query.data?.pages[0]?.counts;
  return { ...query, items, counts };
}

// A6 / A7: 성공하면 목록 전체 invalidate (필터별 캐시까지)
export function useUpdateMemory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: MemoryUpdate }) => updateMemory(id, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["memories"] }),
  });
}

export function useDeleteMemory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => deleteMemory(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["memories"] }),
  });
}
