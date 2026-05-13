import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

_client = None


def get_client():
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError(
                "GROQ_API_KEY not set. "
                "Get a free key at https://console.groq.com and set it as an env var."
            )
        _client = Groq(api_key=api_key)
    return _client


def build_model_context(models, vram_limit):
    lines = []
    for i, m in enumerate(models[:40], 1):
        vram = m.get("vram_estimate", 4)
        if vram > vram_limit:
            continue
        downloads = m.get("downloads", 0)
        likes = m.get("likes", 0)
        tag = m.get("pipeline_tag", "")
        mid = m.get("id", "")
        lines.append(
            "{i}. Model: {mid} | Task: {tag} | VRAM: ~{vram}GB | "
            "Downloads: {dl:,} | Likes: {lk}".format(
                i=i, mid=mid, tag=tag, vram=vram, dl=downloads, lk=likes
            )
        )
    if not lines:
        return "No models available within the VRAM limit."
    return "\n".join(lines)


def rank_models_for_usecase(use_case, models, vram_limit, top_k=5):
    client = get_client()
    context = build_model_context(models, vram_limit)

    if context == "No models available within the VRAM limit.":
        return []

    system_prompt = """You are an expert AI model recommender.
You will be given a list of HuggingFace models and a user's use case.
Your job is to select the BEST models for that use case and return a JSON array.

Rules:
- Only recommend models that fit within the VRAM limit
- Rank by suitability for the use case (most suitable first)
- Return EXACTLY this JSON format, nothing else:
[
  {
    "model_id": "org/model-name",
    "reason": "one sentence why this model fits",
    "confidence": "high|medium|low"
  }
]
- Return at most 5 models
- If no model fits, return an empty array []"""

    user_prompt = "User's use case: {}\n\nAvailable models (VRAM limit: {}GB):\n{}\n\nReturn the top models as a JSON array.".format(
        use_case, vram_limit, context
    )

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            max_tokens=1024,
        )
        raw = response.choices[0].message.content.strip()

        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        ranked = json.loads(raw)

        id_to_model = {m["id"]: m for m in models}
        results = []
        for item in ranked[:top_k]:
            mid = item.get("model_id", "")
            model_data = id_to_model.get(mid, {"id": mid})
            results.append(dict(
                list(model_data.items()) + [
                    ("llm_reason", item.get("reason", "")),
                    ("llm_confidence", item.get("confidence", "medium")),
                ]
            ))
        return results

    except json.JSONDecodeError:
        filtered = [m for m in models if m.get("vram_estimate", 4) <= vram_limit]
        return sorted(filtered, key=lambda x: x.get("downloads", 0), reverse=True)[:top_k]
    except Exception as e:
        raise RuntimeError("Groq API error: {}".format(e))


def generate_use_case_summary(use_case, best_model):
    client = get_client()
    reason = best_model.get("llm_reason", "")
    model_id = best_model.get("id", "unknown")

    prompt = (
        "The user wants to: {}\n\n"
        "The best model recommended is: {}\n"
        "Reason: {}\n\n"
        "Write 2-3 sentences explaining:\n"
        "1. What this model does\n"
        "2. Why it fits the use case\n"
        "3. Any caveats (e.g., VRAM requirements, fine-tuning needed)\n\n"
        "Be concise and practical."
    ).format(use_case, model_id, reason)

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=300,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return reason