from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_public_routes():
    for path in ["/", "/services/", "/booking/", "/ratings/", "/gallery/", "/about/", "/health/", "/robots.txt", "/sitemap.xml"]:
        response = client.get(path)
        assert response.status_code == 200, (path, response.status_code)


def test_booking_validation():
    get_response = client.get("/booking/")
    csrf = client.cookies.get("session")
    assert get_response.status_code == 200
    assert csrf


def test_custom_404():
    response = client.get("/missing-page/")
    assert response.status_code == 404


def test_host_allowlist_accepts_deployment_hosts_and_rejects_unknown_hosts():
    for host in ("kashi-ganga-aarti-app.onrender.com", "kashigangaaarti.in", "www.kashigangaaarti.in"):
        assert client.get("/", headers={"host": host}).status_code == 200
    assert client.get("/", headers={"host": "untrusted.example"}).status_code == 400
