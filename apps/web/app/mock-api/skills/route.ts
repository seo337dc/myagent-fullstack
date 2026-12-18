import { errorJson, skillStore } from "@/mocks/store";
import type { Skill, SkillCreate } from "@/types/api";

// F9 GET /skills (가짜)
export async function GET() {
  await new Promise((r) => setTimeout(r, 150));
  return Response.json({ items: [...skillStore.skills].sort((a, b) => b.created_at.localeCompare(a.created_at)) });
}

// F9 POST /skills: 이름 중복이면 409
export async function POST(req: Request) {
  const b = (await req.json().catch(() => ({}))) as Partial<SkillCreate>;
  const name = (b.name ?? "").trim();
  const description = (b.description ?? "").trim();
  const content = (b.content ?? "").trim();
  if (!name || name.length > 60 || !description || description.length > 300 || !content || content.length > 4000)
    return errorJson(422, "VALIDATION_ERROR", "이름(60자)·언제(300자)·방법(4000자)을 입력해 주세요.");
  if (skillStore.skills.some((s) => s.name.toLowerCase() === name.toLowerCase()))
    return errorJson(409, "CONFLICT", "같은 이름의 스킬이 이미 있어요.");
  const now = new Date().toISOString();
  const s: Skill = { id: crypto.randomUUID(), name, description, content, enabled: true, created_at: now, updated_at: now };
  skillStore.skills.push(s);
  return Response.json(s, { status: 201 });
}
