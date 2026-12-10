"use client";

import { useInfiniteQuery } from "@tanstack/react-query";
import { getMessages } from "@/lib/api";

// A2: 처음 30개 + 위로 스크롤 시 before=next_cursor (F1-01, F1-04)
export function useMessages() {
  const query = useInfiniteQuery({
    queryKey: ["chat", "messages"],
    queryFn: ({ pageParam }) => getMessages(pageParam),
    initialPageParam: null as string | null,
    getNextPageParam: (last) => last.next_cursor,
    staleTime: Infinity,
  });
  // 페이지는 [최신 페이지, 그 이전 페이지, …] 순 → 뒤집어서 오래된 것부터
  const messages = query.data ? [...query.data.pages].reverse().flatMap((p) => p.messages) : [];
  return { ...query, messages };
}
