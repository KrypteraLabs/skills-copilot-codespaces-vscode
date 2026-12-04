from api.app import create_app


def test_health_api_is_offline_and_disables_schema_routes() -> None:
    app = create_app()
    paths = {route.path for route in app.routes}
    assert "/healthz" in paths
    assert "/docs" not in paths
    assert "/openapi.json" not in paths


def test_health_endpoint_only_reports_mock_mode() -> None:
    app = create_app()
    route = next(route for route in app.routes if route.path == "/healthz")
    response = route.endpoint()
    assert response == {
        "status": "ok",
        "mode": "mock",
        "blockchain_connected": False,
    }
