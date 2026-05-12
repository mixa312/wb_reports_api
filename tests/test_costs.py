"""Тесты CRUD на себестоимости."""


def test_create_and_list(auth_client):
    r = auth_client.post("/costs", json={"vendor_code": "sku-1", "cost_rub": 1500.50})
    assert r.status_code == 201

    r = auth_client.get("/costs")
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_update_and_delete(auth_client):
    r = auth_client.post("/costs", json={"vendor_code": "sku-1", "cost_rub": 100})
    cost_id = r.json()["id"]

    r = auth_client.put(f"/costs/{cost_id}", json={"cost_rub": 200})
    assert r.status_code == 200
    assert float(r.json()["cost_rub"]) == 200

    r = auth_client.delete(f"/costs/{cost_id}")
    assert r.status_code == 204


def test_costs_isolated_between_users(client):
    """Юзер А не должен видеть себестоимости юзера Б."""
    client.post("/auth/register", json={"email": "a@a.com", "password": "passw1"})
    ta = client.post("/auth/login", data={"username": "a@a.com", "password": "passw1"}).json()["access_token"]
    client.post("/auth/register", json={"email": "b@b.com", "password": "passw2"})
    tb = client.post("/auth/login", data={"username": "b@b.com", "password": "passw2"}).json()["access_token"]

    client.post("/costs", json={"vendor_code": "sku-A", "cost_rub": 1000},
                headers={"Authorization": f"Bearer {ta}"})

    r = client.get("/costs", headers={"Authorization": f"Bearer {tb}"})
    assert r.json() == []
