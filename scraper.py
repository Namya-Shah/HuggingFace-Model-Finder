import json
import os
import time
from datetime import datetime, timedelta

import requests

CACHE_DIR = ".hf_cache"
CACHE_TTL_HOURS = 24
HF_API_BASE = "https://huggingface.co/api/models"

os.makedirs(CACHE_DIR, exist_ok=True)


def _cache_path(tag):
    safe = tag.replace("/", "_").replace("-", "_")
    return os.path.join(CACHE_DIR, "{}.json".format(safe))


def _is_cache_valid(path):
    if not os.path.exists(path):
        return False
    age = time.time() - os.path.getmtime(path)
    return age < CACHE_TTL_HOURS * 3600


def fetch_models_for_tag(tag, limit=30, force_refresh=False):
    path = _cache_path(tag)
    if not force_refresh and _is_cache_valid(path):
        with open(path, "r") as f:
            return json.load(f)

    params = {
        "pipeline_tag": tag,
        "sort": "downloads",
        "direction": -1,
        "limit": limit,
        "full": "true",
        "config": "true",
    }

    try:
        resp = requests.get(HF_API_BASE, params=params, timeout=15)
        resp.raise_for_status()
        models = resp.json()
    except Exception:
        if os.path.exists(path):
            with open(path, "r") as f:
                return json.load(f)
        return []

    enriched = []
    for m in models:
        enriched.append({
            "id": m.get("id", m.get("modelId", "unknown")),
            "pipeline_tag": m.get("pipeline_tag", tag),
            "downloads": m.get("downloads", 0),
            "likes": m.get("likes", 0),
            "lastModified": m.get("lastModified", ""),
            "tags": m.get("tags", []),
            "cardData": m.get("cardData", {}),
            "siblings": m.get("siblings", []),
        })

    with open(path, "w") as f:
        json.dump(enriched, f)

    return enriched


def fetch_models_for_tags(tags, limit_per_tag=20, force_refresh=False):
    all_models = []
    seen_ids = set()
    for tag in tags:
        models = fetch_models_for_tag(tag, limit=limit_per_tag, force_refresh=force_refresh)
        for m in models:
            if m["id"] not in seen_ids:
                seen_ids.add(m["id"])
                all_models.append(m)
    return all_models


def estimate_vram_from_model(model, default_vram=4):
    siblings = model.get("siblings", [])
    total_bytes = 0
    for s in siblings:
        if isinstance(s, dict):
            fname = s.get("rfilename", "")
            fsize = s.get("size", 0) or 0
            if fname.endswith((".safetensors", ".bin", ".pt", ".gguf")) and fsize:
                total_bytes += fsize

    if total_bytes > 0:
        params = total_bytes / 2
        vram_gb = (params * 2 * 1.2) / (1024 ** 3)
        vram_gb = round(vram_gb * 2) / 2
        return max(1.0, vram_gb)

    return float(default_vram)


def get_cache_age(tag):
    path = _cache_path(tag)
    if not os.path.exists(path):
        return None
    mtime = datetime.fromtimestamp(os.path.getmtime(path))
    delta = datetime.now() - mtime
    if delta < timedelta(minutes=1):
        return "just now"
    elif delta < timedelta(hours=1):
        return "{}m ago".format(int(delta.seconds / 60))
    else:
        return "{}h ago".format(int(delta.seconds / 3600))