"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { deletePage, getPage, getPages, setPagePublic } from "@/lib/api";

// F12: 페이지 목록 (대화에서 page_create로 생기므로 15초마다 다시 불러옴)
export function usePages() {
  return useQuery({ queryKey: ["pages"], queryFn: getPages, select: (d) => d.items, refetchInterval: 15_000 });
}

export function usePage(id: string) {
  return useQuery({ queryKey: ["pages", id], queryFn: () => getPage(id), retry: false });
}

export function useDeletePage() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: deletePage, onSuccess: () => qc.invalidateQueries({ queryKey: ["pages"] }) });
}

// F12 후속(S3-5): 공개/비공개 전환
export function useSetPagePublic(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (isPublic: boolean) => setPagePublic(id, isPublic),
    onSuccess: (page) => {
      qc.setQueryData(["pages", id], page);
      qc.invalidateQueries({ queryKey: ["pages"] });
    },
  });
}
