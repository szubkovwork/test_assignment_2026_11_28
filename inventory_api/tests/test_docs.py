"""Swagger UI отдаёт статическую схему четырёх ручек."""

from aiohttp.test_utils import TestClient, TestServer

from inventory_api.app import create_app


async def test_docs_page_serves_handwritten_schema() -> None:
    """Страница /docs отдаёт статическую схему четырёх ручек."""
    async with TestClient(TestServer(create_app())) as client:
        schema_response = await client.get("/openapi.json")
        page_response = await client.get("/docs")

        assert schema_response.status == 200
        assert schema_response.content_type == "application/json"
        schema = await schema_response.json()
        assert set(schema["paths"]) == {"/receipts", "/issues", "/stock", "/stock/summary"}
        command = schema["components"]["schemas"]["StockCommand"]["required"]
        assert command == ["sku", "qty", "warehouse"]
        stock_parameters = {item["name"]: item for item in schema["paths"]["/stock"]["get"]["parameters"]}
        assert stock_parameters["warehouse"]["required"] is True
        assert stock_parameters["sku"]["required"] is False
        top_n = schema["paths"]["/stock/summary"]["get"]["parameters"][0]
        assert top_n["name"] == "top_n"
        assert top_n["schema"]["default"] == 5

        assert page_response.status == 200
        assert page_response.content_type == "text/html"
        assert "/openapi.json" in await page_response.text()
