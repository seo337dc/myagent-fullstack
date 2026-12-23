"""도구 입력 스키마를 '평평하게' 만들기.

Pydantic이 만든 JSON Schema에는 $defs/$ref, discriminator, const 같은 고급 문법이 들어간다.
OpenAI는 대충 받아주지만 Gemini(OpenAI 호환)는 $ref를 못 찾으면 400을 낸다.
→ 보내기 전에 $ref를 실제 내용으로 펼치고(inline), 모르는 키워드는 쉬운 표현으로 바꾼다.
(프론트 비유: 번들러가 import를 한 파일로 펼쳐 넣는 것)
"""
from typing import Any

_DROP = {"discriminator", "title", "default", "$defs", "definitions", "$schema"}


def _collect_defs(node: Any, out: dict) -> None:
    if isinstance(node, dict):
        for key in ("$defs", "definitions"):
            if isinstance(node.get(key), dict):
                out.update(node[key])
        for v in node.values():
            _collect_defs(v, out)
    elif isinstance(node, list):
        for v in node:
            _collect_defs(v, out)


def flatten_schema(schema: dict) -> dict:
    defs: dict = {}
    _collect_defs(schema, defs)

    def walk(node: Any, seen: tuple[str, ...]) -> Any:
        if isinstance(node, list):
            return [walk(v, seen) for v in node]
        if not isinstance(node, dict):
            return node
        ref = node.get("$ref")
        if isinstance(ref, str):
            name = ref.rsplit("/", 1)[-1]
            if name in defs and name not in seen:  # 순환 참조는 한 번만 펼침
                merged = {**defs[name], **{k: v for k, v in node.items() if k != "$ref"}}
                return walk(merged, (*seen, name))
            return {"type": "object"}
        out: dict = {}
        for k, v in node.items():
            if k in _DROP:
                continue
            if k == "const":
                out["enum"] = [v]
            elif k == "oneOf":
                out["anyOf"] = walk(v, seen)
            elif k == "properties" and isinstance(v, dict):
                out[k] = {pk: walk(pv, seen) for pk, pv in v.items()}  # 속성 이름은 그대로
            else:
                out[k] = walk(v, seen)
        if "enum" in out and "type" not in out and all(isinstance(e, str) for e in out["enum"]):
            out["type"] = "string"
        return out

    return walk(schema, ())
