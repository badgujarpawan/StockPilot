def test_sales_event_can_be_created_updated_and_deleted(client):
    payload = {
        "name": "Test festival promotion",
        "start_date": "2027-03-01",
        "end_date": "2027-03-03",
        "sales_change_pct": 25,
        "notes": "Test only",
    }
    created = client.post("/events", json=payload)
    assert created.status_code == 201
    event_id = created.json()["id"]

    updated_payload = {**payload, "sales_change_pct": -10}
    updated = client.put(f"/events/{event_id}", json=updated_payload)
    assert updated.status_code == 200
    assert updated.json()["sales_change_pct"] == -10

    deleted = client.delete(f"/events/{event_id}")
    assert deleted.status_code == 200
    assert client.get("/events").json() == []
