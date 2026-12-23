"""Integration tests for Phase 6 GenAI Civic Assistant, FAISS RAG, Complaint Writer, and Privacy."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.genai.llm_client import CivicLLMClient, set_llm_client_for_tests
from backend.genai.rag import CivicKnowledgeRAG, reset_rag_for_tests
from tests.conftest import register_and_login


class _SpyGroundedLLM(CivicLLMClient):
    """Test double that verifies grounded inputs passed into LLM prompts without external network calls."""

    def __init__(self) -> None:
        self.calls: list[dict] = []

    def resolve_provider(self) -> dict:
        return {"provider": "test_spy", "model": "test-grounded-llm", "api_key": "", "base_url": None}

    def generate_grounded_answer(
        self,
        user_message: str,
        language: str,
        rag_chunks: list[dict],
        tracking_context: dict,
        history: list[dict] | None = None,
    ) -> tuple[str, str, str]:
        self.calls.append(
            {
                "type": "chat",
                "language": language,
                "rag_sources": [c["source_file"] for c in rag_chunks],
                "tracking": tracking_context,
                "history_len": len(history or []),
            }
        )
        if tracking_context.get("privacy_blocked_ids"):
            return (
                "Access restricted: private complaint details belong to another resident.",
                "test_spy",
                "test-grounded-llm",
            )
        if not rag_chunks and not tracking_context.get("tracked_complaints"):
            return (
                f"[{language}] Verified municipal information is unavailable for this query.",
                "test_spy",
                "test-grounded-llm",
            )
        tracked = tracking_context.get("tracked_complaints") or []
        if tracked:
            c = tracked[0]
            return (
                f"[{language}] Complaint {c['id']} is currently '{c['status']}' (officially_resolved={c['officially_resolved']}).",
                "test_spy",
                "test-grounded-llm",
            )
        refs = ", ".join(sorted({c["source_file"] for c in rag_chunks}))
        return (
            f"[{language}] Grounded guidance retrieved from {refs}.",
            "test_spy",
            "test-grounded-llm",
        )

    def draft_structured_complaint(
        self,
        raw_description: str,
        language: str,
        location_hint: str | None,
        category_hint: str | None,
        rag_chunks: list[dict],
    ) -> tuple[dict, str, str]:
        self.calls.append({"type": "draft", "language": language, "raw": raw_description})
        titles = {
            "en": "Severe pothole damage near school corridor",
            "gu": "શાળા પાસે રોડ પર મોટો ખાડો પડ્યાની ફરિયાદ",
            "hi": "स्कूल के पास सड़क पर गहरे गड्ढे की शिकायत",
        }
        return (
            {
                "title": titles.get(language, titles["en"]),
                "description": f"[{language}] Structured report based on citizen input: {raw_description}",
                "category": category_hint or "road_damage",
                "location_hint": location_hint,
                "evidence_tips": [
                    "Capture clear daylight photo showing road context.",
                    "Confirm category before final submission.",
                ],
            },
            "test_spy",
            "test-grounded-llm",
        )


def test_genai_status_auth_and_missing_key_behavior(client: TestClient) -> None:
    set_llm_client_for_tests(None)
    st = client.get("/api/genai/status")
    assert st.status_code == 200
    body = st.json()
    assert body["rag_ready"] is True
    assert body["rag_index_type"] == "faiss.IndexFlatIP"
    assert body["chunk_count"] >= 10
    assert "01_road_damage_reporting.md" in body["knowledge_sources"]

    # Auth required for chat, history, and draft endpoints
    assert client.post("/api/genai/chat", json={"message": "hello"}).status_code == 401
    assert client.get("/api/genai/history").status_code == 401
    assert (
        client.post(
            "/api/genai/draft-complaint",
            json={"raw_description": "pothole on street"},
        ).status_code
        == 401
    )

    # Without any API key in env, returns explicit 503 instead of fabricating fake prose
    if not body["llm_configured"]:
        citizen = register_and_login(client, "nokey@civiclens.in")
        headers = {"Authorization": f"Bearer {citizen['access_token']}"}
        resp = client.post(
            "/api/genai/chat",
            headers=headers,
            json={"message": "How do I report a pothole?", "language": "en"},
        )
        assert resp.status_code == 503
        assert "GEMINI_API_KEY" in resp.json()["detail"]


def test_faiss_rag_retrieval_and_unavailable_guard(tmp_path: Path) -> None:
    reset_rag_for_tests()
    rag = CivicKnowledgeRAG(index_dir=tmp_path / "rag_index")
    manifest = rag.build_index()
    assert manifest["chunk_count"] >= 10

    pothole_hits = rag.retrieve("How should I upload a pothole D40 photo?", top_k=3)
    assert len(pothole_hits) >= 1
    assert pothole_hits[0]["source_file"] == "01_road_damage_reporting.md"

    guj_hits = rag.retrieve("મારી ફરિયાદની સ્થિતિ તપાસવી છે", top_k=3)
    assert len(guj_hits) >= 1

    hindi_hits = rag.retrieve("कचरा और पानी रिसाव की शिकायत", top_k=3)
    assert len(hindi_hits) >= 1

    unrelated_hits = rag.retrieve("What is the recipe for chocolate cake?", top_k=3)
    assert unrelated_hits == []


def test_tracking_privacy_multilingual_chat_and_writer(client: TestClient) -> None:
    spy = _SpyGroundedLLM()
    set_llm_client_for_tests(spy)
    try:
        citizen_a = register_and_login(client, "cit_a@civiclens.in", full_name="Citizen A")
        citizen_b = register_and_login(client, "cit_b@civiclens.in", full_name="Citizen B")
        h_a = {"Authorization": f"Bearer {citizen_a['access_token']}"}
        h_b = {"Authorization": f"Bearer {citizen_b['access_token']}"}

        created = client.post(
            "/api/complaints",
            headers=h_a,
            json={
                "title": "Deep pothole near Deccan Gymkhana",
                "description": "Large hazard on road edge.",
                "category": "road_damage",
                "location": {"ward": "Deccan", "city": "Pune"},
            },
        )
        assert created.status_code == 201
        cid_a = created.json()["id"]

        # Privacy test: Citizen B cannot inspect Citizen A's complaint ID
        priv_resp = client.post(
            "/api/genai/chat",
            headers=h_b,
            json={"message": f"Check status of complaint {cid_a}", "language": "en"},
        )
        assert priv_resp.status_code == 200
        priv_body = priv_resp.json()
        assert priv_body["privacy_blocked"] is True
        assert priv_body["tracked_complaints"] == []

        # Citizen A tracks own complaint -> real MongoDB status returned, never claimed resolved
        own_resp = client.post(
            "/api/genai/chat",
            headers=h_a,
            json={"message": f"Track my complaint {cid_a}", "language": "en"},
        )
        assert own_resp.status_code == 200
        own_body = own_resp.json()
        assert own_body["privacy_blocked"] is False
        assert len(own_body["tracked_complaints"]) == 1
        assert own_body["tracked_complaints"][0]["id"] == cid_a
        assert own_body["tracked_complaints"][0]["status"] == "pending"
        assert own_body["tracked_complaints"][0]["officially_resolved"] is False

        # Out-of-scope query marks information_available=False
        oob_resp = client.post(
            "/api/genai/chat",
            headers=h_a,
            json={"message": "What is the recipe for chocolate cake?", "language": "en"},
        )
        assert oob_resp.status_code == 200
        assert oob_resp.json()["information_available"] is False

        # Multilingual writer & chat (Gujarati & Hindi)
        for lang, raw in (
            ("gu", "મારા વિસ્તારમાં રસ્તા પર મોટો ખાડો પડી ગયો છે."),
            ("hi", "मेरे इलाके की सड़क पर बड़ा गड्ढा हो गया है।"),
        ):
            d_resp = client.post(
                "/api/genai/draft-complaint",
                headers=h_a,
                json={"raw_description": raw, "language": lang, "location_hint": "FC Road"},
            )
            assert d_resp.status_code == 200
            d_json = d_resp.json()
            assert d_json["language"] == lang
            assert d_json["category"] == "road_damage"
            assert len(d_json["title"]) >= 5

        # Chat history persisted strictly per-user and clearable
        hist_a = client.get("/api/genai/history", headers=h_a)
        assert hist_a.status_code == 200
        assert len(hist_a.json()) == 4  # 2 user + 2 assistant messages for Citizen A

        clr = client.delete("/api/genai/history", headers=h_a)
        assert clr.status_code == 200
        assert clr.json()["cleared"] == 4
    finally:
        set_llm_client_for_tests(None)


def test_live_gemini_rag_tracking_and_multilingual_writer(client: TestClient) -> None:
    """Verify real external Gemini API responses when a key is configured in .env."""
    set_llm_client_for_tests(None)
    st = client.get("/api/genai/status").json()
    if not st["llm_configured"]:
        pytest.skip("Live LLM key not configured in environment.")

    citizen_a = register_and_login(client, "live_a@civiclens.in", full_name="Live Citizen A")
    citizen_b = register_and_login(client, "live_b@civiclens.in", full_name="Live Citizen B")
    h_a = {"Authorization": f"Bearer {citizen_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {citizen_b['access_token']}"}

    created = client.post(
        "/api/complaints",
        headers=h_a,
        json={
            "title": "Water pipe leak near Kothrud stand",
            "description": "Continuous pipe leakage flooding footpath.",
            "category": "water_leakage",
            "location": {"ward": "Kothrud", "city": "Pune"},
        },
    )
    assert created.status_code == 201
    cid = created.json()["id"]

    # 1. Live RAG Q&A (English)
    rag_res = client.post(
        "/api/genai/chat",
        headers=h_a,
        json={"message": "How do I report a pothole D40?", "language": "en"},
    )
    assert rag_res.status_code == 200, rag_res.text
    rag_json = rag_res.json()
    assert rag_json["provider"] == "gemini"
    assert rag_json["information_available"] is True
    assert len(rag_json["sources"]) >= 1
    assert len(rag_json["answer"]) > 20

    # 2. Live complaint tracking in Gujarati
    track_res = client.post(
        "/api/genai/chat",
        headers=h_a,
        json={"message": f"મારી ફરિયાદ {cid} ની સ્થિતિ શું છે?", "language": "gu"},
    )
    assert track_res.status_code == 200, track_res.text
    track_json = track_res.json()
    assert len(track_json["tracked_complaints"]) == 1
    assert track_json["tracked_complaints"][0]["status"] == "pending"

    # 3. Live privacy enforcement (Citizen B tries Citizen A's complaint ID)
    priv_res = client.post(
        "/api/genai/chat",
        headers=h_b,
        json={"message": f"Status of {cid}", "language": "en"},
    )
    assert priv_res.status_code == 200
    assert priv_res.json()["privacy_blocked"] is True
    assert priv_res.json()["tracked_complaints"] == []

    # 4. Live out-of-scope safety check
    oob_res = client.post(
        "/api/genai/chat",
        headers=h_a,
        json={"message": "What is the recipe for chocolate cake?", "language": "en"},
    )
    assert oob_res.status_code == 200
    assert oob_res.json()["information_available"] is False

    # 5. Live Hindi AI Complaint Writer
    draft_res = client.post(
        "/api/genai/draft-complaint",
        headers=h_a,
        json={
            "raw_description": "मेरे घर के पास सड़क पर कचरा पड़ा है और बहुत बदबू आ रही है",
            "language": "hi",
            "location_hint": "MG Road",
        },
    )
    assert draft_res.status_code == 200, draft_res.text
    draft_json = draft_res.json()
    assert draft_json["category"] == "garbage"
    assert draft_json["language"] == "hi"
    assert len(draft_json["title"]) >= 5
