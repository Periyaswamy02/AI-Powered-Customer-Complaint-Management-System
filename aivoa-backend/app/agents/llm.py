import json
from groq import Groq

from app.config import settings

_client = Groq(api_key=settings.groq_api_key)


def call_llm(system_prompt: str, user_prompt: str, model: str = None, json_mode: bool = True) -> str:
    """
    Thin wrapper around the Groq chat completion endpoint.
    Defaults to gemma2-9b-it (fast/cheap) per the mandatory stack;
    pass model=settings.groq_model_strong for harder reasoning nodes
    like root-cause/CAPA recommendation.
    """
    model = model or settings.groq_model_fast

    kwargs = {}
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    completion = _client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
        **kwargs,
    )
    return completion.choices[0].message.content


def call_llm_json(system_prompt: str, user_prompt: str, model: str = None) -> dict:
    raw = call_llm(system_prompt, user_prompt, model=model, json_mode=True)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Gemma sometimes wraps JSON in prose/fences despite json_mode; salvage it.
        start, end = raw.find("{"), raw.rfind("}")
        if start != -1 and end != -1:
            return json.loads(raw[start:end + 1])
        raise
