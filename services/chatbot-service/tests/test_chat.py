import json
from typing import Any

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.integrations.model_adapters import (
    BaseModelAdapter,
    LLMConnectionError,
    LLMTimeoutError,
    MockAdapter,
)
from app.main import create_app


class StaticResponseAdapter(BaseModelAdapter):
    """Test double that returns queued raw strings or raises queued exceptions."""

    def __init__(self, responses: list[str | Exception], model_name: str = "qwen3-test"):
        super().__init__(provider="test", model_name=model_name)
        self._responses = list(responses)
        self.calls = 0

    async def generate(
        self,
        user_message: str,
        system_prompt: str,
        json_schema: dict[str, Any] | None = None,
    ) -> str:
        self.calls += 1
        item = self._responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def _make_client(adapter: BaseModelAdapter | None = None, max_retries: int = 1) -> TestClient:
    settings = Settings(
        llm_provider="mock",
        llm_model="mock-baseline",
        llm_max_retries=max_retries,
    )
    app = create_app(settings=settings, adapter=adapter or MockAdapter())
    return TestClient(app)


def test_health_endpoint() -> None:
    client = _make_client()
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "chatbot-service"
    assert body["llm_provider"] == "mock"
    assert body["llm_model"] == "mock-baseline"


def test_chat_specific_product_english() -> None:
    client = _make_client()
    response = client.post(
        "/api/v1/chat",
        json={
            "message": "looking for a navy blazer for a job interview, max 3000 EGP",
            "session_id": "sess-1",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["session_id"] == "sess-1"
    parsed = body["parsed_request"]
    assert parsed["request_type"] == "specific_product"
    assert parsed["category"] == "Blazers"
    assert parsed["filters"]["color"] == "Navy Blue"
    assert parsed["occasion"] == "job interview"
    assert parsed["budget"]["max"] == 3000.0
    assert parsed["language"] == "en"


def test_chat_occasion_excludes_already_owned() -> None:
    client = _make_client()
    response = client.post(
        "/api/v1/chat",
        json={
            "message": "I'm preparing for a graduation party with budget 3000 EGP. I already have shoes.",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    parsed = body["parsed_request"]
    assert parsed["request_type"] == "occasion_based"
    returned_categories = [c["category"] for c in parsed["categories"]]
    assert "Blazers" in returned_categories
    assert "Formal Shoes" not in returned_categories


def test_chat_ambiguous_returns_clarification() -> None:
    client = _make_client()
    response = client.post(
        "/api/v1/chat",
        json={"message": "can you help me shop?"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "clarification_needed"
    assert body["clarifying_question"] is not None


def test_chat_strips_qwen3_think_tags() -> None:
    qwen_output = (
        "<think>User wants black headphones under 2000 EGP.</think>\n"
        + json.dumps(
            {
                "request_type": "specific_product",
                "category": "headphones",
                "search_query": "black headphones",
                "occasion": None,
                "categories": [],
                "already_owned_items": [],
                "clarifying_question": None,
                "filters": {
                    "color": "black",
                    "brand": None,
                    "size": None,
                    "gender": None,
                    "occasion": None,
                },
                "budget": {"min": None, "max": 2000, "currency": "EGP"},
                "language": "en",
            }
        )
    )
    client = _make_client(adapter=StaticResponseAdapter([qwen_output]))
    response = client.post(
        "/api/v1/chat",
        json={"message": "black headphones under 2000"},
    )
    assert response.status_code == 200
    parsed = response.json()["parsed_request"]
    assert parsed["category"] == "Headphones"
    assert parsed["filters"]["color"] == "Black"
    assert parsed["budget"]["max"] == 2000.0


def test_chat_self_repair_retry_on_invalid_json() -> None:
    valid_json = json.dumps(
        {
            "request_type": "specific_product",
            "category": "Sports Shoes",
            "search_query": "black sneakers",
            "occasion": None,
            "categories": [],
            "already_owned_items": [],
            "clarifying_question": None,
            "filters": {
                "color": "Black",
                "brand": None,
                "size": None,
                "gender": None,
                "occasion": None,
            },
            "budget": {"min": None, "max": 1500, "currency": "EGP"},
            "language": "ar",
        }
    )
    adapter = StaticResponseAdapter(["not valid json at all", valid_json])
    client = _make_client(adapter=adapter, max_retries=1)
    response = client.post(
        "/api/v1/chat",
        json={"message": "عايز كوتشي أسود أقل من 1500 جنيه"},
    )
    assert response.status_code == 200
    assert adapter.calls == 2
    assert response.json()["parsed_request"]["category"] == "Sports Shoes"


def test_chat_blank_message_returns_422() -> None:
    client = _make_client()
    response = client.post("/api/v1/chat", json={"message": "   "})
    assert response.status_code == 422


def test_chat_upstream_error_mapping() -> None:
    conn_client = _make_client(
        adapter=StaticResponseAdapter([LLMConnectionError("Ollama down")]),
        max_retries=0,
    )
    assert conn_client.post("/api/v1/chat", json={"message": "navy blazer"}).status_code == 503

    timeout_client = _make_client(
        adapter=StaticResponseAdapter([LLMTimeoutError("Timed out")]),
        max_retries=0,
    )
    assert timeout_client.post("/api/v1/chat", json={"message": "navy blazer"}).status_code == 504

    bad_json_client = _make_client(
        adapter=StaticResponseAdapter(["{broken"]),
        max_retries=0,
    )
    assert bad_json_client.post("/api/v1/chat", json={"message": "navy blazer"}).status_code == 502


class RecordingRetrievalClient:
    """In-memory test double recording calls from ChatbotService to RetrievalService."""

    enabled = True

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ):
        from app.schemas.shopping import RetrievedProduct

        self.calls.append({"query": query, "top_k": top_k, "filters": filters or {}})
        cat = (filters or {}).get("category") or "General"
        brand = (filters or {}).get("brand") or "TestBrand"
        product = RetrievedProduct(
            product_id=len(self.calls),
            score=0.91,
            title=f"{brand} Sample {cat}",
            category=cat,
            brand=brand,
            price=950.0,
            currency="EGP",
        )
        mode = "strict" if cat != "General" else "unfiltered"
        return [product], mode


def test_all_four_cases_with_retrieval_wired() -> None:
    retrieval = RecordingRetrievalClient()
    settings = Settings(llm_provider="mock", llm_model="mock-baseline")
    app = create_app(settings=settings, adapter=MockAdapter(), retrieval_client=retrieval)
    client = TestClient(app)

    # Case 1: Occasion-based (no explicit category -> infers Blazers + Formal Shoes -> bundle retrieval)
    res1 = client.post(
        "/api/v1/chat",
        json={"message": "I'm preparing for a graduation party with budget 3000 EGP"},
    )
    assert res1.status_code == 200
    body1 = res1.json()
    assert body1["status"] == "ready"
    assert len(body1["category_plans"]) == 2
    assert body1["estimated_total"] == 1900.0
    assert body1["within_budget"] is True
    assert body1["meta"]["filter_mode"] == "occasion_bundle"
    assert len(retrieval.calls) == 2

    # Case 2: Implicit / Egyptian slang ("كوتشي أسود" -> Sports Shoes + Black)
    res2 = client.post(
        "/api/v1/chat",
        json={"message": "عايز كوتشي أسود أقل من 1500 جنيه"},
    )
    assert res2.status_code == 200
    body2 = res2.json()
    assert body2["parsed_request"]["category"] == "Sports Shoes"
    assert len(body2["products"]) == 1
    assert retrieval.calls[-1]["filters"]["category"] == "Sports Shoes"
    assert retrieval.calls[-1]["filters"]["color"] == "Black"
    assert retrieval.calls[-1]["filters"]["price_max"] == 1500.0

    # Case 3: Ambiguous / too vague -> skips retrieval completely!
    calls_before_case3 = len(retrieval.calls)
    res3 = client.post("/api/v1/chat", json={"message": "can you help me shop?"})
    assert res3.status_code == 200
    body3 = res3.json()
    assert body3["status"] == "clarification_needed"
    assert body3["clarifying_question"] is not None
    assert body3["products"] == []
    assert body3["category_plans"] == []
    assert len(retrieval.calls) == calls_before_case3

    # Case 4: Open / brand-only query (category=None -> searches whole catalog with brand + price filter)
    res4 = client.post("/api/v1/chat", json={"message": "Nike under 2000"})
    assert res4.status_code == 200
    body4 = res4.json()
    assert body4["status"] == "ready"
    assert body4["parsed_request"]["category"] is None
    assert body4["parsed_request"]["filters"]["brand"] == "Nike"
    assert len(body4["products"]) == 1
    assert retrieval.calls[-1]["filters"]["category"] is None
    assert retrieval.calls[-1]["filters"]["brand"] == "Nike"
    assert retrieval.calls[-1]["filters"]["price_max"] == 2000.0
