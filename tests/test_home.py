
def test_home_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Welcome to AI Document Platform"
    assert data["status"] == "Project is running successfully"
