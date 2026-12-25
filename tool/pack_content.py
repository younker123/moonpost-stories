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
MAX_CLIP = 24 * 1024 * 1024
MAX_MOVIE = 160 * 1024 * 1024

def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def replace_file(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(data)
    os.replace(temp, path)

def pack(source, video_output=None, bundle=False):
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", data["id"]):
        raise ValueError("이야기 ID에는 영문 소문자, 숫자, - 또는 _를 사용하세요.")
    if data["format"] != 1 or type(data["revision"]) is not int or data["revision"] < 1:
        raise ValueError("format은 1, revision은 1 이상의 정수여야 합니다.")
    for key in ("summary", "title"):
        if not data[key].strip():
            raise ValueError(f"{key}을 입력하세요.")
    if data.get("presentation", "classic") not in ("classic", "action"):
        raise ValueError("presentation은 classic 또는 action입니다.")
    terms = data.get("terms", [])
    if not isinstance(terms, list) or len(terms) > 32 or any(not isinstance(t, str) or not t.strip() or len(t) > 40 for t in terms):
        raise ValueError("학습 단어는 40자 이내로 32개까지 입력하세요.")
    scenes = data["scenes"]
    if not 1 <= len(scenes) <= 300 or data["start"] not in scenes:
        raise ValueError("첫 장면과 장면 수를 확인하세요.")
    embedded = data.pop("media", {})
    data["media"] = {}
    movie = data.get("movieRevision")
    if movie is not None and (type(movie) is not int or movie <= data["revision"]):
        raise ValueError("movieRevision은 기존 revision보다 큰 정수여야 합니다.")
    total = 0
    edges = {}
    for key, scene in scenes.items():
        if "video" in scene or "poster" in scene:
            raise ValueError("video와 poster는 자동으로 생성됩니다. 원본에는 movieRevision을 지정하세요.")
        if movie is not None:
            if not re.fullmatch("[a-zA-Z0-9_-]{1,64}",key) or "audio" not in scene:
                raise ValueError(f"영상 장면의 ID 또는 대체 음성을 확인하세요: {key}")
            video = (source.parent / "video" / (key+".mp4")).resolve()
            if not video.is_relative_to(source.parent.resolve()) or not 0 < video.stat().st_size <= MAX_CLIP:
                raise ValueError(f"영상은 장면당 24 MiB까지 가능합니다: {key}")
            raw = video.read_bytes()
            total += len(raw)
            if total > MAX_MOVIE or raw[4:8]!=b"ftyp" or b"avc1" not in raw or b"mp4a" not in raw:
                raise ValueError(f"{key}의 MP4 형식(H.264/AAC) 또는 한 편의 영상 합계(160 MiB)를 확인하세요.")
            digest = hashlib.sha256(raw).hexdigest()
            name = f"movies/{digest}.mp4"
            scene["video"] = {"sha256":digest,"bytes":len(raw)}
            if video_output is not None:
                replace_file(video_output / name, raw)
            if bundle and (data["id"]=="moon-letter" or data["id"].startswith(("firefly-", "case-"))):
                replace_file(ROOT / "assets" / name, raw)
            poster = video.with_suffix(".webp")
            if poster.is_file():
                if not poster.resolve().is_relative_to(source.parent.resolve()) or poster.stat().st_size>512*1024:
                    raise ValueError(f"대표 그림이 너무 큽니다: {key}")
                scene["poster"] = f"video/{key}.webp"
                data["media"][scene["poster"]] = base64.b64encode(poster.read_bytes()).decode("ascii")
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


def make_shelf(root, output, entries, sources, bundle):
    config = root / "shelf" / "index.json"
    if not config.exists():
        return {}, {}
    data = json.loads(config.read_text(encoding="utf-8-sig"))
    ids = {e["id"] for e in entries}
    hidden = set(data.get("hidden", []))
    if not hidden.issubset(ids):
        raise ValueError(f"숨김 목록의 ID를 확인하세요. {hidden - ids}")
    entries[:] = [e for e in entries if e["id"] not in hidden]
    if not entries:
        raise ValueError("공개할 이야기가 없습니다.")
    art, assets = {}, {}
    extensions = (".png", ".webp", ".jpg", ".jpeg")
    if bundle:
        for p in [*(ROOT / "assets").glob("*"), *(ROOT / "assets/cases").glob("*")]:
            if p.suffix.lower() in extensions:
                assets[hashlib.sha256(p.read_bytes()).hexdigest()] = p.relative_to(ROOT).as_posix()

    def image(path):
        path = path.resolve()
        ext = path.suffix.lower()
        if not path.is_relative_to(root.resolve()) or ext not in extensions or not 0 < path.stat().st_size <= 2*1024*1024:
            raise ValueError(f"책장 그림의 위치, 형식, 용량(2 MiB)을 확인하세요. {path}")
        raw = path.read_bytes()
        if not (raw.startswith(b"\x89PNG\r\n\x1a\n") or raw.startswith(b"\xff\xd8\xff") or
                (raw.startswith(b"RIFF") and raw[8:12] == b"WEBP")):
            raise ValueError(f"그림 파일을 확인하세요. {path}")
        key = hashlib.sha256(raw).hexdigest()
        if key not in art:
            target = f"covers/{key}{ext}"
            replace_file(output / target, raw)
            art[key] = {"path": target, "bytes": len(raw)}
            if bundle and key not in assets:
                assets[key] = f"assets/shelf-{key}{ext}"
                replace_file(ROOT / assets[key], raw)
        return key

    def text(d, name, default=None):
        v = d.get(name, default)
        if not isinstance(v, str) or not v.strip() or len(v) > 240:
            raise ValueError(f"책장 문구를 확인하세요. {name}")
        return v

    shelf = {"title": text(data, "title"), "sections": [], "covers": {}, "art": art}
    if data.get("logo"):
        shelf["logo"] = image(config.parent / data["logo"])
    used, categories = set(), set()
    for row in data["sections"]:
        key = text(row, "id")
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", key) or key in categories or key == "uncategorized":
            raise ValueError(f"섹션 ID를 확인하세요. {key}")
        categories.add(key)
        section = {"id": key, "label": text(row, "label"), "title": text(row, "title", row["label"]),
                   "icon": row.get("icon", "book"), "layout": row.get("layout", "list"),
                   "color": row.get("color", "#6543BA"), "books": []}
        if section["layout"] not in ("list", "moon", "feature", "wide") or not re.fullmatch("#[a-fA-F0-9]{6}", section["color"]):
            raise ValueError(f"섹션의 layout 또는 color를 확인하세요. {key}")
        if section["icon"] not in ("book", "mail", "search", "star", "heart", "movie", "school", "science"):
            raise ValueError(f"탭 아이콘을 확인하세요. {key}")
        for name in ("eyebrow", "description", "heading", "prefix"):
            if name in row:
                section[name] = text(row, name)
        for name in ("banner", "tabImage", "defaultCover"):
            if row.get(name):
                section[name] = image(config.parent / row[name])
        for book in row.get("books", []):
            if book in used or book not in ids:
                raise ValueError(f"중복되었거나 존재하지 않는 이야기입니다. {book}")
            used.add(book)
            if book not in hidden:
                section["books"].append(book)
        shelf["sections"].append(section)

    # Explicit placements take priority. A completely new series is still discoverable.
    for book in sorted(ids - hidden - used):
        matches = [s for s in shelf["sections"] if s.get("prefix") and book.startswith(s["prefix"])]
        if len(matches) > 1:
            raise ValueError(f"두 섹션의 prefix에 해당하는 이야기입니다. {book}")
        if not matches and "uncategorized" not in categories:
            categories.add("uncategorized")
            shelf["sections"].append({"id":"uncategorized", "label":"새 이야기", "title":"새로 도착한 이야기",
                                      "layout":"list", "icon":"star", "color":"#6543BA", "books":[]})
        (matches[0] if matches else shelf["sections"][-1])["books"].append(book)

    for s in shelf["sections"]:
        for key in s["books"]:
            folder, start = sources[key]
            candidates = [folder / ("cover"+ext) for ext in extensions]
            if re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", start):
                candidates.append(folder / "video" / (start+".webp"))
            cover = next((p for p in candidates if p.is_file()), None)
            if cover:
                shelf["covers"][key] = image(cover)
            elif "defaultCover" in s:
                shelf["covers"][key] = s["defaultCover"]
    if len(categories) > 64 or sum(a["bytes"] for a in art.values()) > 96 * 1024 * 1024:
        raise ValueError("책장은 섹션 64개, 그림 합계 96 MiB까지 지원합니다.")
    return {"shelf": shelf}, {k:assets[k] for k in art} if bundle else {}

def build(source_dir, output, bundle=False):
    sources = {}
    entries, files, ids = [], [], set()
    bundled = []
    for source in sorted([*source_dir.glob("*/story.json"), *source_dir.glob("*.json")]):
        item, blob = pack(source, output, bundle)
        if item["id"] in ids:
            raise ValueError("이야기 ID가 겹칩니다.")
        ids.add(item["id"])
        folder = source.parent if source.name == 'story.json' else source_dir / item['id']
        sources[item["id"]] = (folder, item["start"])
        digest = hashlib.sha256(blob).hexdigest()
        name = f"books/{item['id']}-{digest}.json"
        files.append((output / name, blob))
        if bundle and item["id"] == "moon-letter":
            files.append((ROOT / "assets/first.json", blob))
        entries.append({**{key: item[key] for key in ("id", "revision", "title", "summary")},
                        "path": name, "sha256": digest, "bytes": len(blob)})
        if "movieRevision" in item:
            entries[-1]["movieRevision"]=item["movieRevision"]
            entries[-1]["movieBytes"]=sum(s["video"]["bytes"] for s in item["scenes"].values())
        if bundle and item["id"].startswith(("firefly-", "case-")):
            files.append((ROOT / "assets" / (item["id"] + ".json"), blob))
            bundled.append(entries[-1])
    if not entries:
        raise ValueError("이야기 폴더에 story.json이 없습니다.")
    for path, blob in files:
        replace_file(path, blob)
    first = next((e for e in entries if e['id'] == 'moon-letter'), None)
    layout, assets = make_shelf(source_dir, output, entries, sources, bundle)
    catalog = encode({"format": 1, "stories": entries, **layout})
    if len(entries) > 500 or len(catalog) > 512 * 1024:
        raise ValueError("목록 크기(512 KiB) 또는 이야기 수(500편)를 확인하세요.")
    if bundle:
        replace_file(ROOT / "assets/bundled.json", encode({"format": 1, "stories": bundled,
            "firstEntry": first, "bundledArt": assets, **layout}))
    replace_file(output / "catalog.json", catalog)
    replace_file(output / "_headers", b"/catalog.json\n  Cache-Control: no-cache\n/books/*\n  Cache-Control: public, max-age=31536000, immutable\n")
    print(f"{len(entries)}편 준비 완료: {output}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "content")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs" / "이야기서버")
    parser.add_argument("--bundle", action="store_true", help="앱에 내장할 첫 이야기 파일도 갱신")
    args = parser.parse_args()
    build(args.source, args.out, args.bundle)
