"use client";

import { useInfiniteQuery } from "@tanstack/react-query";
import { getMessages } from "@/lib/api";

// A2: 처음 30개 + 위로 스크롤 시 before=next_cursor (F1-01, F1-04)
// projectId가 없으면 메인 대화. 대화마다 캐시가 따로 (queryKey에 포함)
export function useMessages(projectId?: string | null) {
  const query = useInfiniteQuery({
    queryKey: ["chat", "messages", projectId ?? "main"],
    queryFn: ({ pageParam }) => getMessages(pageParam, 30, projectId),
    initialPageParam: null as string | null,
    getNextPageParam: (last) => last.next_cursor,
    staleTime: Infinity,
  });
  // 페이지는 [최신 페이지, 그 이전 페이지, …] 순 → 뒤집어서 오래된 것부터
  const messages = query.data ? [...query.data.pages].reverse().flatMap((p) => p.messages) : [];
  return { ...query, messages };
}
