// F5 블록: type으로 구분되는 discriminated union (나중에 api.gen.ts로 교체)
export type TextBlock = { type: "text"; text: string };
export type TableBlock = { type: "table"; title: string; columns: string[]; rows: string[][] };
export type SummaryBlock = { type: "summary"; title: string; markdown: string };
export type LinksBlock = { type: "links"; items: { url: string; label: string; image_url?: string }[] };
export type Block = TextBlock | TableBlock | SummaryBlock | LinksBlock;
