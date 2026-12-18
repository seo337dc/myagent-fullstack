import { errorJson, skillNotFound, skillStore } from "@/mocks/store";
import type { SkillUpdate } from "@/types/api";

type Ctx = { params: Promise<{ id: string }> };

// F9 PATCH {name?, description?, content?, enabled?}
export async function PATCH(req: Request, { params }: Ctx) {
  const { id } = await params;
  const s = skillStore.skills.find((x) => x.id === id);
  if (!s) return skillNotFound();
  const b = (await req.json().catch(() => ({}))) as SkillUpdate;
  if (Object.values(b).every((v) => v === undefined)) return errorJson(422, "VALIDATION_ERROR", "바꿀 값을 하나 이상 보내 주세요.");
  if (b.name !== undefined) {
    const n = b.name.trim();
    if (!n || n.length > 60) return errorJson(422, "VALIDATION_ERROR", "이름은 1~60자로 입력해 주세요.");
    if (n.toLowerCase() !== s.name.toLowerCase() && skillStore.skills.some((x) => x.name.toLowerCase() === n.toLowerCase()))
      return errorJson(409, "CONFLICT", "같은 이름의 스킬이 이미 있어요.");
    s.name = n;
  }
  if (b.description !== undefined) s.description = b.description.trim() || s.description;
  if (b.content !== undefined) s.content = b.content.trim() || s.content;
  if (b.enabled !== undefined) s.enabled = b.enabled;
  s.updated_at = new Date().toISOString();
  return Response.json(s);
}

export async function DELETE(_: Request, { params }: Ctx) {
  const { id } = await params;
  const i = skillStore.skills.findIndex((x) => x.id === id);
  if (i < 0) return skillNotFound();
  skillStore.skills.splice(i, 1);
  return new Response(null, { status: 204 });
}
