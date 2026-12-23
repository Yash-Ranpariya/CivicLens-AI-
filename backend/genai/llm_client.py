"""Environment-configured multi-provider LLM client for CivicLens AI GenAI Assistant."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from backend.config import get_settings

LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "gu": "Gujarati (ગુજરાતી script)",
    "hi": "Hindi (हिन्दी Devanagari script)",
}

VALID_CATEGORIES = (
    "road_damage",
    "garbage",
    "water_leakage",
    "street_infrastructure",
    "other",
)


class LLMNotConfiguredError(RuntimeError):
    """Raised when no real LLM API key or reachable Ollama host is configured."""


class LLMProviderError(RuntimeError):
    """Raised when the upstream LLM provider call fails."""


class CivicLLMClient:
    """Grounded civic assistant & complaint writer backed by real LLM APIs."""

    def resolve_provider(self) -> dict[str, Any]:
        settings = get_settings()
        pref = settings.llm_provider.lower().strip()
        gemini_key = (settings.gemini_api_key or settings.google_api_key).strip()
        openai_key = settings.openai_api_key.strip()
        groq_key = settings.groq_api_key.strip()
        generic_key = settings.llm_api_key.strip()
        custom_url = settings.llm_base_url.strip()

        if pref in ("gemini", "google") or (pref == "auto" and gemini_key):
            if not gemini_key:
                raise LLMNotConfiguredError(
                    "LLM_PROVIDER is set to Gemini, but GEMINI_API_KEY is not configured in .env."
                )
            return {
                "provider": "gemini",
                "model": settings.llm_model.strip() or "gemini-3.5-flash-lite",
                "api_key": gemini_key,
                "base_url": None,
            }

        if pref == "openai" or (pref == "auto" and openai_key):
            if not openai_key:
                raise LLMNotConfiguredError(
                    "LLM_PROVIDER is set to OpenAI, but OPENAI_API_KEY is not configured in .env."
                )
            return {
                "provider": "openai",
                "model": settings.llm_model.strip() or "gpt-4o-mini",
                "api_key": openai_key,
                "base_url": custom_url or None,
            }

        if pref == "groq" or (pref == "auto" and groq_key):
            if not groq_key:
                raise LLMNotConfiguredError(
                    "LLM_PROVIDER is set to Groq, but GROQ_API_KEY is not configured in .env."
                )
            return {
                "provider": "groq",
                "model": settings.llm_model.strip() or "llama-3.3-70b-versatile",
                "api_key": groq_key,
                "base_url": custom_url or "https://api.groq.com/openai/v1",
            }

        if pref == "openai_compatible" or (pref == "auto" and generic_key and custom_url):
            if not (generic_key and custom_url):
                raise LLMNotConfiguredError(
                    "OpenAI-compatible provider requires LLM_API_KEY and LLM_BASE_URL in .env."
                )
            return {
                "provider": "openai_compatible",
                "model": settings.llm_model.strip() or "gpt-4o-mini",
                "api_key": generic_key,
                "base_url": custom_url,
            }

        if pref == "ollama":
            return {
                "provider": "ollama",
                "model": settings.llm_model.strip() or "llama3.2",
                "api_key": "",
                "base_url": custom_url or "http://127.0.0.1:11434",
            }

        raise LLMNotConfiguredError(
            "No live LLM API key configured. Set GEMINI_API_KEY, OPENAI_API_KEY, GROQ_API_KEY, "
            "or LLM_PROVIDER=ollama in .env to enable GenAI responses."
        )

    def status(self) -> dict[str, Any]:
        try:
            cfg = self.resolve_provider()
            return {
                "llm_configured": True,
                "llm_provider": cfg["provider"],
                "llm_model": cfg["model"],
                "status_message": f"Connected via {cfg['provider']} ({cfg['model']}).",
            }
        except LLMNotConfiguredError as exc:
            return {
                "llm_configured": False,
                "llm_provider": None,
                "llm_model": None,
                "status_message": str(exc),
            }

    def _call_chat_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        history: list[dict[str, str]] | None = None,
        json_mode: bool = False,
    ) -> tuple[str, str, str]:
        cfg = self.resolve_provider()
        provider = cfg["provider"]
        model = cfg["model"]

        if provider == "gemini":
            try:
                from google import genai
                from google.genai import types

                client = genai.Client(api_key=cfg["api_key"])
                contents: list[str] = []
                for msg in (history or [])[-6:]:
                    role_label = "Citizen" if msg.get("role") == "user" else "Assistant"
                    contents.append(f"{role_label}: {msg.get('content', '')}")
                contents.append(user_prompt)

                gen_cfg = types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.2,
                    response_mime_type="application/json" if json_mode else None,
                )
                pinned = bool(get_settings().llm_model.strip())
                candidates = (
                    [model]
                    if pinned
                    else [model, "gemini-3.1-flash-lite", "gemini-3.5-flash"]
                )
                last_exc: Exception | None = None
                for cand in candidates:
                    try:
                        resp = client.models.generate_content(
                            model=cand,
                            contents="\n\n".join(contents),
                            config=gen_cfg,
                        )
                        text = (resp.text or "").strip()
                        if not text:
                            raise LLMProviderError(f"Gemini model '{cand}' returned an empty response.")
                        return text, provider, cand
                    except Exception as exc:
                        last_exc = exc
                        msg_low = str(exc).lower()
                        transient = any(k in msg_low for k in ("503", "unavailable", "429", "resource_exhausted", "high demand"))
                        if not transient:
                            raise
                raise LLMProviderError(f"Gemini API call failed across fallback models: {last_exc}")
            except LLMProviderError:
                raise
            except Exception as exc:
                raise LLMProviderError(f"Gemini API call failed: {exc}") from exc

        if provider in ("openai", "groq", "openai_compatible"):
            try:
                from openai import OpenAI

                kwargs: dict[str, Any] = {"api_key": cfg["api_key"]}
                if cfg["base_url"]:
                    kwargs["base_url"] = cfg["base_url"]
                client = OpenAI(**kwargs)
                messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
                for msg in (history or [])[-6:]:
                    role = msg.get("role", "user")
                    if role in ("user", "assistant"):
                        messages.append({"role": role, "content": msg.get("content", "")})
                messages.append({"role": "user", "content": user_prompt})

                req_kwargs: dict[str, Any] = {
                    "model": model,
                    "messages": messages,
                    "temperature": 0.2,
                }
                if json_mode and provider == "openai":
                    req_kwargs["response_format"] = {"type": "json_object"}
                resp = client.chat.completions.create(**req_kwargs)
                text = (resp.choices[0].message.content or "").strip()
                if not text:
                    raise LLMProviderError(f"{provider} returned an empty response.")
                return text, provider, model
            except LLMProviderError:
                raise
            except Exception as exc:
                raise LLMProviderError(f"{provider} API call failed: {exc}") from exc

        if provider == "ollama":
            try:
                messages = [{"role": "system", "content": system_prompt}]
                for msg in (history or [])[-6:]:
                    if msg.get("role") in ("user", "assistant"):
                        messages.append({"role": msg["role"], "content": msg.get("content", "")})
                messages.append({"role": "user", "content": user_prompt})
                payload: dict[str, Any] = {
                    "model": model,
                    "messages": messages,
                    "stream": False,
                    "options": {"temperature": 0.2},
                }
                if json_mode:
                    payload["format"] = "json"
                resp = httpx.post(
                    f"{cfg['base_url'].rstrip('/')}/api/chat",
                    json=payload,
                    timeout=45.0,
                )
                resp.raise_for_status()
                text = (resp.json().get("message", {}).get("content") or "").strip()
                if not text:
                    raise LLMProviderError("Ollama returned an empty response.")
                return text, provider, model
            except Exception as exc:
                raise LLMProviderError(f"Ollama call failed: {exc}") from exc

        raise LLMNotConfiguredError("Unsupported LLM provider.")

    def generate_grounded_answer(
        self,
        user_message: str,
        language: str,
        rag_chunks: list[dict[str, Any]],
        tracking_context: dict[str, Any],
        history: list[dict[str, str]] | None = None,
    ) -> tuple[str, str, str]:
        lang_name = LANGUAGE_NAMES.get(language, "English")
        system_prompt = (
            "You are the CivicLens AI Municipal Civic Assistant.\n"
            f"Respond strictly in {lang_name}.\n"
            "STRICT GROUNDING & SAFETY RULES:\n"
            "1. Rely ONLY on the VERIFIED KNOWLEDGE BASE EXCERPTS and VERIFIED MONGODB COMPLAINT RECORDS provided below.\n"
            "2. NEVER invent government rules, bylaw fines, SLA timeframes, hotline numbers, or complaint statuses.\n"
            "3. NEVER declare a complaint officially resolved unless its MongoDB record has status == 'resolved'.\n"
            "4. If tracking reports 'privacy_blocked_ids', clearly state that access to another citizen's private complaint is restricted.\n"
            "5. If both knowledge base excerpts and MongoDB tracking records lack information to answer the user's question, explicitly inform the user that verified information is not available in CivicLens AI records.\n"
            "6. When referencing municipal procedures, cite the exact source filename in brackets, e.g. [01_road_damage_reporting.md]."
        )

        kb_block = (
            "\n\n".join(
                f"[Source: {c['source_file']} | Section: {c['section_title']}]\n{c['text']}"
                for c in rag_chunks
            )
            if rag_chunks
            else "NO RELEVANT KNOWLEDGE BASE DOCUMENTS RETRIEVED."
        )

        db_block = json.dumps(tracking_context, indent=2, ensure_ascii=False)
        user_prompt = (
            f"VERIFIED KNOWLEDGE BASE EXCERPTS:\n{kb_block}\n\n"
            f"VERIFIED MONGODB COMPLAINT RECORDS:\n{db_block}\n\n"
            f"USER QUESTION:\n{user_message}"
        )
        return self._call_chat_completion(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            history=history,
            json_mode=False,
        )

    def draft_structured_complaint(
        self,
        raw_description: str,
        language: str,
        location_hint: str | None,
        category_hint: str | None,
        rag_chunks: list[dict[str, Any]],
    ) -> tuple[dict[str, Any], str, str]:
        lang_name = LANGUAGE_NAMES.get(language, "English")
        system_prompt = (
            "You are the CivicLens AI Complaint Writer.\n"
            f"Convert the citizen's informal issue note into a clear, factual municipal complaint in {lang_name}.\n"
            "Return STRICT VALID JSON only (no markdown fences) with these exact keys:\n"
            "- title: concise 5-14 word summary\n"
            "- description: clear factual 2-4 sentence description preserving only facts stated by the citizen (do not invent addresses, dates, or injuries)\n"
            f"- category: one of {list(VALID_CATEGORIES)}\n"
            "- location_hint: concise location phrase from the note (or null if unstated)\n"
            "- evidence_tips: array of 2-3 short photo/submission tips drawn ONLY from the retrieved CivicLens guidelines"
        )

        kb_block = (
            "\n\n".join(
                f"[Source: {c['source_file']} | Section: {c['section_title']}]\n{c['text']}"
                for c in rag_chunks
            )
            if rag_chunks
            else "No extra guidelines retrieved."
        )
        user_prompt = (
            f"GUIDELINES:\n{kb_block}\n\n"
            f"CITIZEN RAW NOTE: {raw_description}\n"
            f"OPTIONAL LOCATION HINT: {location_hint or 'Not provided'}\n"
            f"OPTIONAL CATEGORY HINT: {category_hint or 'Auto-classify'}"
        )

        raw_text, provider, model = self._call_chat_completion(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            json_mode=True,
        )
        cleaned = re.sub(r"^```(?:json)?|```$", "", raw_text.strip(), flags=re.MULTILINE).strip()
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise LLMProviderError(f"LLM returned non-JSON complaint draft: {exc}") from exc

        cat = str(parsed.get("category", "other")).strip()
        if cat not in VALID_CATEGORIES:
            cat = category_hint if category_hint in VALID_CATEGORIES else "other"

        tips = parsed.get("evidence_tips") or []
        if not isinstance(tips, list):
            tips = [str(tips)]

        return (
            {
                "title": str(parsed.get("title", "")).strip()[:180] or "Civic Infrastructure Issue Report",
                "description": str(parsed.get("description", "")).strip()[:3000] or raw_description,
                "category": cat,
                "location_hint": parsed.get("location_hint") or location_hint,
                "evidence_tips": [str(t).strip() for t in tips[:4] if str(t).strip()],
            },
            provider,
            model,
        )


_llm_client: CivicLLMClient | None = None


def get_llm_client() -> CivicLLMClient:
    global _llm_client
    if _llm_client is None:
        _llm_client = CivicLLMClient()
    return _llm_client


def set_llm_client_for_tests(client: CivicLLMClient | None) -> None:
    global _llm_client
    _llm_client = client
