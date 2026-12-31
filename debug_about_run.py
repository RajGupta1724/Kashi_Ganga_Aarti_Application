from fastapi.testclient import TestClient

from app.main import app


response = TestClient(app).get("/about/")
print("STATUS", response.status_code)
print("HAS ABOUT SECTION:", "About Our Site" in response.text)
