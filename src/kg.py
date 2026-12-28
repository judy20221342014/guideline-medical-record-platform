# -*- coding: utf-8 -*-
"""双层知识库：个人工作区（草稿）+ 共享权威库（审定版）。"""

import json
import hashlib
import shutil
from datetime import datetime
from pathlib import Path

from src.scoring import enrich_card
from src.template_quality import ensure_concept_cards, upgrade_cards, upgrade_framework
from src.provenance import normalize_sources, publish_blockers


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = PROJECT_ROOT / "data"
SHARED_DIR = DATA_ROOT / "共享库"
WORKSPACE_DIR = DATA_ROOT / "工作区"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _write_kg(directory: Path, data: dict, disease: str | None = None) -> None:
    cards = data.get("cards", [])
    framework = data.get("record_framework", {})
    if disease:
        cards = upgrade_cards(cards, disease)
        framework = upgrade_framework(framework, disease)
    cards = ensure_concept_cards(framework, cards)
    _write_cards(directory, cards)
    (directory / "disease_profile.json").write_text(
        json.dumps(data.get("disease_profile", {}), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (directory / "record_framework.json").write_text(
        json.dumps(framework, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _write_cards(directory: Path, cards: list[dict]) -> None:
    cards_dir = directory / "cards"
    cards_dir.mkdir(parents=True, exist_ok=True)
    for stale in cards_dir.glob("*.json"):
        stale.unlink()
    for card in cards:
        card = _normalize_card(card)
        card = enrich_card(card)
        name = card.get("name", "card")
        safe = "".join(ch for ch in name if ch.isalnum() or ch in "_-")
        (cards_dir / f"{safe}.json").write_text(
            json.dumps(card, ensure_ascii=False, indent=2), encoding="utf-8"
        )


def _normalize_card(card: dict) -> dict:
    card = dict(card)
    if "方式/分类" in card:
        if "方式" not in card:
            card["方式"] = card.pop("方式/分类")
        else:
            card.pop("方式/分类")
    card.setdefault("status", "草稿")
    if "sources" in card:
        card["sources"] = normalize_sources(card.get("sources"))
    return card


def _load_cards(directory: Path) -> list[dict]:
    cards_dir = directory / "cards"
    if not cards_dir.exists():
        return []
    cards = []
    for path in sorted(cards_dir.glob("*.json")):
        cards.append(json.loads(path.read_text(encoding="utf-8")))
    return cards


# ---------- 个人工作区 ----------

def workspace_dir(user: str, disease: str) -> Path:
    return WORKSPACE_DIR / user / disease


def save_draft(user: str, disease: str, data: dict, source: str = "") -> Path:
    directory = workspace_dir(user, disease)
    _write_kg(directory, data, disease)
    (directory / "meta.json").write_text(
        json.dumps(
            {"status": "草稿", "disease": disease, "author": user, "source": source, "created": _now()},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return directory


def list_drafts(user: str | None = None) -> list[dict]:
    drafts = []
    root = WORKSPACE_DIR if user is None else WORKSPACE_DIR / user
    if not root.exists():
        return drafts
    for meta_path in sorted(root.rglob("meta.json")):
        meta = _load_json(meta_path)
        drafts.append(
            {
                "user": meta_path.parent.parent.name,
                "disease": meta.get("disease", meta_path.parent.name),
                "meta": meta,
            }
        )
    return drafts


def load_draft(user: str, disease: str) -> dict:
    directory = workspace_dir(user, disease)
    return {
        "disease_profile": _load_json(directory / "disease_profile.json"),
        "record_framework": _load_json(directory / "record_framework.json"),
        "cards": _load_cards(directory),
    }


def write_draft_cards(user: str, disease: str, cards: list[dict]) -> None:
    _write_cards(workspace_dir(user, disease), cards)


def write_draft_framework(user: str, disease: str, framework: dict) -> None:
    """仅供审核编辑页保存问诊项的依据/挂卡关系，不覆盖卡片与疾病画像。"""
    directory = workspace_dir(user, disease)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "record_framework.json").write_text(
        json.dumps(framework, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def preserve_reviewed_cards(new_cards: list[dict], old_cards: list[dict]) -> tuple[list[dict], list[str]]:
    protected = {card.get("name"): card for card in old_cards if card.get("status") == "已审定"}
    if not protected:
        return new_cards, []
    merged = []
    new_names = set()
    preserved = []
    for card in new_cards:
        name = card.get("name", "")
        if name in protected:
            merged.append(protected[name])
            preserved.append(name)
        else:
            merged.append(card)
        new_names.add(name)
    for name, card in protected.items():
        if name not in new_names:
            merged.append(card)
            preserved.append(name)
    return merged, preserved


def add_draft_card(user: str, disease: str, name: str) -> None:
    directory = workspace_dir(user, disease)
    (directory / "cards").mkdir(parents=True, exist_ok=True)
    card = {"name": name, "status": "草稿", "title": "", "定义": ""}
    safe = "".join(ch for ch in name if ch.isalnum() or ch in "_-") or "card"
    (directory / "cards" / f"{safe}.json").write_text(
        json.dumps(card, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def copy_shared_to_draft(user: str, disease: str) -> Path:
    return save_draft(user, disease, load_shared(disease), source="从共享库复制")


# ---------- 共享权威库 ----------

def shared_dir(disease: str) -> Path:
    return SHARED_DIR / disease


def has_shared(disease: str) -> bool:
    return (shared_dir(disease) / "record_framework.json").exists()


def shared_meta(disease: str) -> dict:
    return _load_json(shared_dir(disease) / "meta.json")


def list_shared_diseases() -> list[str]:
    if not SHARED_DIR.exists():
        return []
    return sorted(p.name for p in SHARED_DIR.iterdir() if (p / "meta.json").exists())


def load_shared(disease: str) -> dict:
    directory = shared_dir(disease)
    return {
        "disease_profile": _load_json(directory / "disease_profile.json"),
        "record_framework": _load_json(directory / "record_framework.json"),
        "cards": _load_cards(directory),
    }


def _snapshot_shared(disease: str) -> None:
    target = shared_dir(disease)
    if not (target / "record_framework.json").exists():
        return
    version = shared_meta(disease).get("version", "1")
    history_dir = target / "历史" / f"v{version}"
    if history_dir.exists():
        shutil.rmtree(history_dir)
    history_dir.mkdir(parents=True, exist_ok=True)
    for name in ["meta.json", "disease_profile.json", "record_framework.json"]:
        source = target / name
        if source.exists():
            shutil.copy2(source, history_dir / name)
    cards_source = target / "cards"
    if cards_source.exists():
        shutil.copytree(cards_source, history_dir / "cards")
    _prune_history(disease, keep=5)


def _prune_history(disease: str, keep: int = 5) -> None:
    root = shared_dir(disease) / "历史"
    if not root.exists():
        return
    def version_key(name: str):
        raw = name[1:] if name.startswith("v") else name
        return parse_version(raw)
    dirs = sorted(
        [p for p in root.iterdir() if p.is_dir()],
        key=lambda p: version_key(p.name),
        reverse=True,
    )
    for extra in dirs[keep:]:
        shutil.rmtree(extra)


def _kg_fingerprint(data: dict) -> str:
    payload = {
        "disease_profile": data.get("disease_profile", {}),
        "record_framework": data.get("record_framework", {}),
        "cards": sorted(
            [dict(card) for card in data.get("cards", [])],
            key=lambda card: card.get("name", ""),
        ),
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def list_history(disease: str) -> list[str]:
    root = shared_dir(disease) / "历史"
    if not root.exists():
        return []
    def version_key(name: str):
        raw = name[1:] if name.startswith("v") else name
        return parse_version(raw)
    return sorted(
        (p.name for p in root.iterdir() if p.is_dir()),
        key=version_key,
        reverse=True,
    )


def load_history(disease: str, version: str) -> dict:
    directory = shared_dir(disease) / "历史" / version
    return {
        "meta": _load_json(directory / "meta.json"),
        "disease_profile": _load_json(directory / "disease_profile.json"),
        "record_framework": _load_json(directory / "record_framework.json"),
        "cards": _load_cards(directory),
    }


def _card_fingerprint(card: dict) -> str:
    raw = json.dumps(card, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def diff_kg(old: dict, new: dict) -> dict:
    old_cards = {card.get("name"): card for card in old.get("cards", [])}
    new_cards = {card.get("name"): card for card in new.get("cards", [])}

    def items_map(data):
        result = {}
        for section in data.get("record_framework", {}).get("sections", []):
            for item in section.get("items", []):
                result[(section.get("name", ""), item.get("field", ""))] = item
        return result

    old_items = items_map(old)
    new_items = items_map(new)

    return {
        "cards_added": [name for name in new_cards if name not in old_cards],
        "cards_removed": [name for name in old_cards if name not in new_cards],
        "cards_changed": [
            name
            for name in old_cards
            if name in new_cards and _card_fingerprint(old_cards[name]) != _card_fingerprint(new_cards[name])
        ],
        "items_added": [(section, field) for (section, field) in new_items if (section, field) not in old_items],
        "items_removed": [(section, field) for (section, field) in old_items if (section, field) not in new_items],
    }


def parse_version(value) -> tuple[int, int]:
    text = str(value or "0")
    if "." in text:
        major, minor = text.split(".", 1)
        return int(major), int(minor)
    try:
        return int(text), 0
    except ValueError:
        return 0, 0


def next_version(current, bump: str) -> str:
    major, minor = parse_version(current)
    if bump == "major":
        return f"{major + 1}.0"
    return f"{major}.{minor + 1}"


def promote_draft(user: str, disease: str, reviewer: str, bump: str = "minor") -> str:
    source = workspace_dir(user, disease)
    if not (source / "record_framework.json").exists():
        raise ValueError("工作区暂无该病种的草稿")
    data = load_draft(user, disease)
    framework = upgrade_framework(data.get("record_framework", {}), disease)
    upgraded = {
        "disease_profile": data.get("disease_profile", {}),
        "record_framework": framework,
        "cards": ensure_concept_cards(framework, upgrade_cards(data.get("cards", []), disease)),
    }
    blockers = publish_blockers(upgraded)
    if blockers:
        raise ValueError("发布前检查未通过：" + "；".join(blockers))
    if (shared_dir(disease) / "record_framework.json").exists():
        current = load_shared(disease)
        current_framework = upgrade_framework(current.get("record_framework", {}), disease)
        normalized_current = {
            "disease_profile": current.get("disease_profile", {}),
            "record_framework": current_framework,
            "cards": ensure_concept_cards(current_framework, upgrade_cards(current.get("cards", []), disease)),
        }
        if _kg_fingerprint(normalized_current) == _kg_fingerprint(upgraded):
            return str(shared_meta(disease).get("version", "1.0"))
    version = next_version(shared_meta(disease).get("version", "0.0"), bump)
    _snapshot_shared(disease)
    target = shared_dir(disease)
    _write_kg(target, upgraded, disease)
    (target / "meta.json").write_text(
        json.dumps(
            {
                "status": "已审定",
                "disease": disease,
                "version": version,
                "reviewer": reviewer,
                "source_from": user,
                "promoted_at": _now(),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return version
