"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createPanel, deletePanel, getPanels, refreshPanel, updatePanel } from "@/lib/api";
import type { PanelCreate, PanelUpdate } from "@/types/api";

// F11: 서버 스케줄러가 값을 바꾸므로 20초마다 다시 불러온다 (polling). 아직 값 없는(pending) 패널이 있으면 5초마다.
export function usePanels() {
  return useQuery({
    queryKey: ["panels"],
    queryFn: getPanels,
    select: (d) => d.items,
    refetchInterval: (q) => (q.state.data?.items.some((p) => p.status === "pending") ? 5_000 : 20_000),
  });
}

function useInvalidating<V, R>(fn: (v: V) => Promise<R>) {
  const qc = useQueryClient();
  return useMutation({ mutationFn: fn, onSuccess: () => qc.invalidateQueries({ queryKey: ["panels"] }) });
}

export const useCreatePanel = () => useInvalidating((b: PanelCreate) => createPanel(b));
export const useUpdatePanel = () => useInvalidating(({ id, body }: { id: string; body: PanelUpdate }) => updatePanel(id, body));
export const useDeletePanel = () => useInvalidating((id: string) => deletePanel(id));
export const useRefreshPanel = () => useInvalidating((id: string) => refreshPanel(id));
