import uuid
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.models.asset import AssetType, AssetStatus
from app.schemas.ai_schema import (
    AssetFilter, 
    AICategorizationResult, 
    AIRiskAssessmentResult, 
    AIReportResult
)


def test_health_check(client: TestClient) -> None:
    """
    Test that the root health check endpoint returns 200 and details.
    """
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_query_empty_database(client: TestClient) -> None:
    """
    Test that semantic query handles an empty database gracefully.
    (Executed first when the DB has no assets)
    """
    response = client.post("/api/v1/query/", json={"query": "Show active domains"})
    assert response.status_code == 200
    res_data = response.json()
    assert "empty" in res_data["result_summary"].lower()
    assert res_data["matched_assets"] == []


def test_report_empty_database_initially(client: TestClient) -> None:
    """
    Test that report generation handles an empty database gracefully.
    (Executed first when the DB has no assets)
    """
    response = client.post("/api/v1/report/", json={})
    assert response.status_code == 200
    res_data = response.json()
    assert "no matching assets found" in res_data["markdown"].lower()
    assert res_data["json_data"]["total_assets"] == 0


def test_bulk_import_json(client: TestClient) -> None:
    """
    Test bulk importing of assets and relationships via JSON body.
    """
    payload = {
        "assets": [
            {
                "id": "11111111-1111-1111-1111-111111111111",
                "type": "domain",
                "value": "import-test.com",
                "status": "active",
                "source": "manual",
                "metadata_json": {"env": "dev"},
                "tags": ["testing"]
            },
            {
                "id": "22222222-2222-2222-2222-222222222222",
                "type": "ip_address",
                "value": "10.0.0.1",
                "status": "active",
                "source": "dns",
                "metadata_json": {"provider": "aws"},
                "tags": ["testing"]
            }
        ],
        "relationships": [
            {
                "source_asset_id": "11111111-1111-1111-1111-111111111111",
                "target_asset_id": "22222222-2222-2222-2222-222222222222",
                "relationship_type": "resolves_to"
            }
        ]
    }
    response = client.post("/api/v1/import/", json=payload)
    assert response.status_code == 201
    res_data = response.json()
    assert res_data["total_records"] == 3
    assert res_data["imported"] == 3
    assert res_data["updated"] == 0
    assert res_data["skipped"] == 0


def test_bulk_import_idempotency_and_merging(client: TestClient) -> None:
    """
    Test that importing duplicate records updates timestamps, merges metadata/tags,
    and changes status from stale back to active.
    """
    # Setup: Import a stale asset
    stale_asset = {
        "assets": [
            {
                "id": "33333333-3333-3333-3333-333333333333",
                "type": "domain",
                "value": "idempotency-test.com",
                "status": "stale",
                "source": "manual",
                "metadata_json": {"owner": "Finance"},
                "tags": ["deprecated"]
            }
        ]
    }
    res_setup = client.post("/api/v1/import/", json=stale_asset)
    assert res_setup.status_code == 201

    # Re-import the same asset with new metadata, tag
    re_import_payload = {
        "assets": [
            {
                "type": "domain",
                "value": "idempotency-test.com",
                "status": "active",
                "source": "manual",
                "metadata_json": {"region": "us-east-1", "owner": "Operations"},
                "tags": ["prod", "deprecated"]
            }
        ]
    }
    res_import = client.post("/api/v1/import/", json=re_import_payload)
    assert res_import.status_code == 201
    assert res_import.json()["updated"] == 1

    # Verify updates via semantic query mock
    with patch("app.services.ai_service.get_query_chain") as mock_get_chain:
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = AssetFilter(
            is_supported=True,
            reasoning="Find idempotency-test.com domain",
            type=AssetType.DOMAIN,
            value_contains="idempotency-test.com"
        )
        mock_get_chain.return_value = mock_chain

        query_res = client.post("/api/v1/query/", json={"query": "Find idempotency-test.com"})
        assert query_res.status_code == 200
        assets = query_res.json()["matched_assets"]
        assert len(assets) == 1
        asset = assets[0]
        assert asset["status"] == "active"
        assert asset["metadata_json"]["owner"] == "Operations"
        assert asset["metadata_json"]["region"] == "us-east-1"
        tag_names = {tag["name"] for tag in asset["tags"]}
        assert "prod" in tag_names
        assert "deprecated" in tag_names


def test_bulk_import_validation_errors(client: TestClient) -> None:
    """
    Test that invalid assets and relationships are skipped without breaking the import.
    """
    payload = {
        "assets": [
            {
                "type": "invalid_type",
                "value": "bad-asset.com",
                "source": "manual"
            },
            {
                "id": "44444444-4444-4444-4444-444444444444",
                "type": "domain",
                "value": "valid-with-errors.com",
                "source": "manual"
            }
        ],
        "relationships": [
            {
                "source_asset_id": "44444444-4444-4444-4444-444444444444",
                "target_asset_id": "99999999-9999-9999-9999-999999999999",
                "relationship_type": "depends_on"
            }
        ]
    }
    response = client.post("/api/v1/import/", json=payload)
    assert response.status_code == 201
    res_data = response.json()
    assert res_data["imported"] == 1
    assert res_data["skipped"] == 2
    assert len(res_data["validation_errors"]) == 2


def test_bulk_import_file_upload(client: TestClient) -> None:
    """
    Test bulk importing of assets using a JSON file upload (multipart/form-data).
    """
    file_content = '{"assets": [{"type": "technology", "value": "Nginx", "source": "scanner"}]}'
    files = {"file": ("assets.json", file_content, "application/json")}
    response = client.post("/api/v1/import/", files=files)
    assert response.status_code == 201
    res_data = response.json()
    assert res_data["imported"] == 1


def test_semantic_query_success(client: TestClient) -> None:
    """
    Test semantic querying with mocked LangChain model.
    """
    with patch("app.services.ai_service.get_query_chain") as mock_get_chain:
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = AssetFilter(
            is_supported=True,
            reasoning="Searching for technology type Nginx",
            type=AssetType.TECHNOLOGY,
            value_contains="nginx"
        )
        mock_get_chain.return_value = mock_chain

        response = client.post("/api/v1/query/", json={"query": "Find nginx technologies"})
        assert response.status_code == 200
        res_data = response.json()
        assert "nginx" in res_data["result_summary"].lower()
        assert len(res_data["matched_assets"]) == 1


def test_semantic_query_unsupported(client: TestClient) -> None:
    """
    Test that unsupported queries return HTTP 400 Bad Request.
    """
    with patch("app.services.ai_service.get_query_chain") as mock_get_chain:
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = AssetFilter(
            is_supported=False,
            reasoning="Unsupported query: Request is not related to IT asset management.",
        )
        mock_get_chain.return_value = mock_chain

        response = client.post("/api/v1/query/", json={"query": "what is the capital of France?"})
        assert response.status_code == 400
        assert "unsupported request" in response.json()["detail"].lower()


def test_risk_assessment_success(client: TestClient) -> None:
    """
    Test risk assessment logic with mocked AI response.
    """
    with patch("app.services.ai_service.get_risk_assessment_chain") as mock_get_chain:
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = AIRiskAssessmentResult(
            risk_level="High",
            risk_score=8.5,
            explanation="Asset runs obsolete database software.",
            recommended_actions=["Upgrade software to modern version."]
        )
        mock_get_chain.return_value = mock_chain

        # Assess the resolved ResolvesTo target asset from import
        payload = {"asset_id": "22222222-2222-2222-2222-222222222222"}
        response = client.post("/api/v1/risk/", json=payload)
        assert response.status_code == 200
        res_data = response.json()
        assert res_data["risk_level"] == "High"
        assert res_data["risk_score"] == 8.5
        assert "obsolete" in res_data["explanation"].lower()


def test_risk_assessment_not_found(client: TestClient) -> None:
    """
    Test that risk assessment returns 404 for a non-existent asset ID.
    """
    random_id = str(uuid.uuid4())
    response = client.post("/api/v1/risk/", json={"asset_id": random_id})
    assert response.status_code == 404


def test_risk_assessment_openai_failure(client: TestClient) -> None:
    """
    Test risk assessment handling of OpenAI service failures.
    """
    with patch("app.services.ai_service.get_risk_assessment_chain") as mock_get_chain:
        mock_chain = MagicMock()
        mock_chain.invoke.side_effect = Exception("OpenAI Connection Timeout")
        mock_get_chain.return_value = mock_chain

        payload = {"asset_id": "22222222-2222-2222-2222-222222222222"}
        response = client.post("/api/v1/risk/", json=payload)
        assert response.status_code == 502
        assert "openai service error" in response.json()["detail"].lower()


def test_categorize_success_and_db_enrichment(client: TestClient) -> None:
    """
    Test categorization, metadata suggestion, and verification of database updates.
    """
    with patch("app.services.ai_service.get_categorization_chain") as mock_get_chain:
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = AICategorizationResult(
            environment="Production",
            category="Domain Name Service",
            criticality="Critical",
            suggested_metadata={"dns_provider": "Cloudflare"},
            reasoning="DNS entry identified without test tags"
        )
        mock_get_chain.return_value = mock_chain

        asset_id = "11111111-1111-1111-1111-111111111111"
        response = client.post("/api/v1/categorize/", json={"asset_id": asset_id})
        assert response.status_code == 200
        res_data = response.json()
        assert res_data["environment"] == "Production"
        assert res_data["suggested_metadata"]["dns_provider"] == "Cloudflare"

        # Verify DB reflects the updates (tag and metadata enrichment)
        with patch("app.services.ai_service.get_query_chain") as mock_query_chain:
            mock_q = MagicMock()
            mock_q.invoke.return_value = AssetFilter(
                is_supported=True,
                reasoning="Fetch specific asset for tag audit",
                type=AssetType.DOMAIN,
                value_contains="import-test.com"
            )
            mock_query_chain.return_value = mock_q

            asset_check = client.post("/api/v1/query/", json={"query": "audit import-test.com"})
            assert asset_check.status_code == 200
            asset = asset_check.json()["matched_assets"][0]
            
            # Check environment tag is saved
            tag_names = {t["name"] for t in asset["tags"]}
            assert "production" in tag_names
            # Check category & metadata fields are saved
            assert asset["metadata_json"]["inferred_category"] == "Domain Name Service"
            assert asset["metadata_json"]["inferred_criticality"] == "Critical"
            assert asset["metadata_json"]["dns_provider"] == "Cloudflare"


def test_categorize_not_found(client: TestClient) -> None:
    """
    Test that categorization returns 404 for a non-existent asset ID.
    """
    random_id = str(uuid.uuid4())
    response = client.post("/api/v1/categorize/", json={"asset_id": random_id})
    assert response.status_code == 404


def test_report_generation_success(client: TestClient) -> None:
    """
    Test report generation and verify database-derived metrics inside the JSON block.
    """
    with patch("app.services.ai_service.get_report_chain") as mock_get_chain:
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = AIReportResult(
            markdown="# Executive Summary Report\n\n- Infrastructure is stable.\n",
            recommendations=["Keep system updated."]
        )
        mock_get_chain.return_value = mock_chain

        response = client.post("/api/v1/report/", json={"type": "domain"})
        assert response.status_code == 200
        res_data = response.json()
        assert "executive summary report" in res_data["markdown"].lower()
        
        # Verify guardrails: asset counts and metrics are derived accurately from database
        json_metrics = res_data["json_data"]
        assert json_metrics["total_assets"] > 0
        assert "domain" in json_metrics["counts_by_type"]
        assert json_metrics["counts_by_type"]["domain"] >= 2  # imports from previous test cases
