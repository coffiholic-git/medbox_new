def _register(client, role, email, name="Acme Pharma"):
    res = client.post("/api/auth/register", json={"name": name, "email": email, "password": "password123", "role": role})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


PRODUCT = {"name": "Metformin", "strength": "500 mg", "form": "Tablet", "batchNumber": "B-101", "expiry": "11/2028"}


def test_pharma_creates_product_and_patient_resolves_name(client):
    pharma = _register(client, "pharma", "acme@pharma.test")
    patient = _register(client, "primary_user", "pat@test.test", "Pat")

    res = client.post("/api/pharma/products", json=PRODUCT, headers=pharma)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["qrPayload"] == f"MEDBOX:{body['code']}"
    assert body["company"] == "Acme Pharma"

    # Patient resolves both the full QR text and the bare code.
    for key in (body["qrPayload"], body["code"]):
        found = client.get(f"/api/pharma/lookup/{key}", headers=patient)
        assert found.status_code == 200, found.text
        assert found.json()["name"] == "Metformin"
        assert found.json()["batchNumber"] == "B-101"


def test_non_pharma_cannot_create_or_list(client):
    patient = _register(client, "primary_user", "pat@test.test", "Pat")
    assert client.post("/api/pharma/products", json=PRODUCT, headers=patient).status_code == 403
    assert client.get("/api/pharma/products", headers=patient).status_code == 403
    # No token at all => demo identity, also rejected.
    assert client.post("/api/pharma/products", json=PRODUCT).status_code == 403


def test_lookup_requires_sign_in_and_unknown_code_404s(client):
    assert client.get("/api/pharma/lookup/abc").status_code == 401
    patient = _register(client, "primary_user", "pat@test.test", "Pat")
    assert client.get("/api/pharma/lookup/nope", headers=patient).status_code == 404


def test_company_only_sees_and_deletes_own_products(client):
    a = _register(client, "pharma", "a@pharma.test", "A Co")
    b = _register(client, "pharma", "b@pharma.test", "B Co")
    pid = client.post("/api/pharma/products", json=PRODUCT, headers=a).json()["id"]

    assert client.get("/api/pharma/products", headers=b).json() == []
    assert client.delete(f"/api/pharma/products/{pid}", headers=b).status_code == 404
    assert len(client.get("/api/pharma/products", headers=a).json()) == 1
    assert client.delete(f"/api/pharma/products/{pid}", headers=a).status_code == 200
    assert client.get("/api/pharma/products", headers=a).json() == []


def test_blank_name_rejected(client):
    pharma = _register(client, "pharma", "acme@pharma.test")
    res = client.post("/api/pharma/products", json={**PRODUCT, "name": "   "}, headers=pharma)
    assert res.status_code == 422
