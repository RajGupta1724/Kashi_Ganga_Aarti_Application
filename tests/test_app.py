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
