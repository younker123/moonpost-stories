"""Build a complete folder for static hosting from the story authoring folders."""
import argparse
import base64
import hashlib
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 32 * 1024 * 1024

def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def replace_file(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(data)
    os.replace(temp, path)

def pack(source):
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", data["id"]):
        raise ValueError("이야기 ID에는 영문 소문자, 숫자, - 또는 _를 사용하세요.")
    if data["format"] != 1 or type(data["revision"]) is not int or data["revision"] < 1:
        raise ValueError("format은 1, revision은 1 이상의 정수여야 합니다.")
    for key in ("summary", "title"):
        if not data[key].strip():
            raise ValueError(f"{key}을 입력하세요.")
    scenes = data["scenes"]
    if not 1 <= len(scenes) <= 300 or data["start"] not in scenes:
        raise ValueError("첫 장면과 장면 수를 확인하세요.")
    embedded = data.pop("media", {})
    data["media"] = {}
    edges = {}
    for key, scene in scenes.items():
        for field in ("speaker", "caption", "chapter"):
            if not scene[field].strip():
                raise ValueError(f"{key}의 {field}을 입력하세요.")
        choices = scene.get("choices", [])
        if len(choices) > 6 or (choices and "next" in scene):
            raise ValueError(f"{key}의 다음 장면 또는 선택지를 확인하세요.")
        if scene.get("pose", "fox") not in ("fox", "pair", "child", "none"):
            raise ValueError(f"{key}의 캐릭터 배치를 확인하세요.")
        edges[key] = [scene["next"]] if "next" in scene else [choice["to"] for choice in choices]
        if any(t not in scenes for t in edges[key]) or any(not c["label"].strip() for c in choices):
            raise ValueError(f"{key}의 선택지와 연결을 확인하세요.")
        for field, formats in (("audio", (".mp3", ".wav", ".m4a")), ("background", (".webp", ".jpg", ".jpeg", ".png"))):
            if field not in scene:
                continue
            name = scene[field]
            asset = (source.parent / name).resolve()
            if not asset.is_relative_to(source.parent.resolve()) or asset.suffix.lower() not in formats:
                raise ValueError(f"지원하지 않는 자료 경로: {name}")
            if name not in data["media"]:
                raw = base64.b64decode(embedded[name], validate=True) if name in embedded else asset.read_bytes()
                if not raw or len(raw) > MAX_BYTES:
                    raise ValueError(f"자료 크기를 확인하세요: {name}")
                data["media"][name] = base64.b64encode(raw).decode("ascii")
    ends = {key for key, targets in edges.items() if not targets}
    while True:
        grew = ends | {key for key, targets in edges.items() if ends.intersection(targets)}
        if grew == ends:
            break
        ends = grew
    if ends != set(scenes):
        raise ValueError("모든 장면에서 엔딩에 도달할 수 있어야 합니다.")
    if "word" in data:
        for field in ("term","meaning","example"):
            if not data["word"][field].strip():
                raise ValueError("낱말, 뜻, 예문을 모두 입력하세요.")
    blob = encode(data)
    if len(blob) > MAX_BYTES:
        raise ValueError("한 이야기의 최대 크기는 32 MiB입니다. 음성은 MP3 사용을 권합니다.")
    return data, blob

def build(source_dir, output, bundle=False):
    entries, files, ids = [], [], set()
    for source in sorted([*source_dir.glob("*/story.json"), *source_dir.glob("*.json")]):
        item, blob = pack(source)
        if item["id"] in ids:
            raise ValueError("이야기 ID가 겹칩니다.")
        ids.add(item["id"])
        digest = hashlib.sha256(blob).hexdigest()
        name = f"books/{item['id']}-{digest}.json"
        files.append((output / name, blob))
        if bundle and item["id"] == "moon-letter":
            files.append((ROOT / "assets/first.json", blob))
        entries.append({**{key: item[key] for key in ("id", "revision", "title", "summary")},
                        "path": name, "sha256": digest, "bytes": len(blob)})
    if not entries:
        raise ValueError("이야기 폴더에 story.json이 없습니다.")
    for path, blob in files:
        replace_file(path, blob)
    replace_file(output / "catalog.json", encode({"format": 1, "stories": entries}))
    replace_file(output / "_headers", b"/catalog.json\n  Cache-Control: no-cache\n/books/*\n  Cache-Control: public, max-age=31536000, immutable\n")
    print(f"{len(entries)}편 준비 완료: {output}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "content")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs" / "이야기서버")
    parser.add_argument("--bundle", action="store_true", help="앱에 내장할 첫 이야기 파일도 갱신")
    args = parser.parse_args()
    build(args.source, args.out, args.bundle)
