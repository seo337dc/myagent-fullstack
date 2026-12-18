"use client";

import { useEffect, useLayoutEffect, useRef, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useMessages } from "@/hooks/useMessages";
import { useChatStream } from "@/hooks/useChatStream";
import { MessageItem } from "./MessageItem";
import { Composer } from "./Composer";

type Props = {
  projectId?: string | null; // 없으면 메인 대화 (F2: 같은 화면을 프로젝트에서도 재사용)
  title?: string;
  headerRight?: ReactNode;
  readOnly?: ReactNode; // 보관된 프로젝트: 입력창 대신 보여줄 안내
  emptyHint?: string;
};

export function ChatView({ projectId = null, title = "메인 대화", headerRight, readOnly, emptyHint }: Props) {
  const history = useMessages(projectId);
  const chat = useChatStream(projectId);
  const qc = useQueryClient();
  const messages = [...history.messages, ...chat.live];

  const scrollRef = useRef<HTMLDivElement>(null);
  const topRef = useRef<HTMLDivElement>(null);
  const prevHeight = useRef<number | null>(null);
  const stickToBottom = useRef(true);

  // 새 내용이 오면 맨 아래로 (사용자가 위를 보고 있으면 그대로)
  useLayoutEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    if (prevHeight.current !== null) {
      // 과거 메시지가 위에 붙었을 때 보던 위치 유지
      el.scrollTop += el.scrollHeight - prevHeight.current;
      prevHeight.current = null;
    } else if (stickToBottom.current) {
      el.scrollTop = el.scrollHeight;
    }
  });

  // F1-04: 맨 위가 보이면 이전 페이지 로드 (IntersectionObserver)
  useEffect(() => {
    const el = topRef.current;
    if (!el) return;
    const io = new IntersectionObserver(([entry]) => {
      if (entry?.isIntersecting && history.hasNextPage && !history.isFetchingNextPage) {
        prevHeight.current = scrollRef.current?.scrollHeight ?? null;
        history.fetchNextPage();
      }
    }, { root: scrollRef.current });
    io.observe(el);
    return () => io.disconnect();
  }, [history.hasNextPage, history.isFetchingNextPage, history.fetchNextPage]);

  const onScroll = () => {
    const el = scrollRef.current;
    if (el) stickToBottom.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
  };

  return (
    <>
      <header className="flex h-14 shrink-0 items-center justify-between border-b border-neutral-200 bg-white px-5">
        <h1 className="truncate font-semibold">{title}</h1>
        {headerRight ?? <span className="text-xs text-neutral-400">⚙</span>}
      </header>

      <div ref={scrollRef} onScroll={onScroll} className="flex-1 overflow-y-auto">
        <div className="mx-auto flex max-w-3xl flex-col gap-4 px-4 py-6">
          <div ref={topRef} className="h-1" />
          {history.isFetchingNextPage && <p className="text-center text-xs text-neutral-400">이전 대화 불러오는 중…</p>}
          {history.isPending && <p className="text-center text-sm text-neutral-400">대화를 불러오는 중…</p>}
          {history.isError && (
            <div className="rounded-xl bg-red-50 p-3 text-center text-sm text-red-700">
              대화를 불러오지 못했어요. <button onClick={() => history.refetch()} className="underline">다시 시도</button>
            </div>
          )}
          {!history.isPending && messages.length === 0 && (
            <p className="mt-20 whitespace-pre-line text-center text-neutral-400">{emptyHint ?? "무엇이든 물어보세요."}</p>
          )}
          {messages.map((m) => (
            <MessageItem key={m.id} message={m} approval={{ decisions: chat.decisions, busy: chat.isStreaming, onDecide: chat.decide }} />
          ))}
          {chat.error && (
            <div className="flex items-center gap-3 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">
              <span>{chat.error.message}</span>
              {chat.error.retryable && (
                <button onClick={chat.retry} className="ml-auto rounded-lg bg-red-600 px-3 py-1 text-white">다시 시도</button>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="mx-auto w-full max-w-3xl px-4 pb-4">
        {readOnly ?? (
          <Composer
            isStreaming={chat.isStreaming}
            onSend={async (t) => {
              stickToBottom.current = true;
              await chat.send(t);
              // 프로젝트 목록은 최근 대화순 → 답변이 끝나면 다시 불러오기
              if (projectId) qc.invalidateQueries({ queryKey: ["projects"] });
            }}
            onStop={chat.stop}
          />
        )}
      </div>
    </>
  );
}
