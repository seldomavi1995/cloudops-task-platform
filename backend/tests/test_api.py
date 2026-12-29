def test_liveness_probe(client):
    resp = client.get("/healthz")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "version" in body


def test_metrics_endpoint_exposes_custom_metrics(client):
    client.get("/healthz")
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "cloudops_http_requests_total" in resp.text
    assert "cloudops_http_request_duration_seconds" in resp.text


def test_task_crud_and_cache_lifecycle(client):
    # Create
    create_resp = client.post(
        "/api/v1/tasks",
        json={
            "title": "Configure Trivy image scan gate",
            "description": "Fail CI pipeline on CRITICAL CVEs",
            "status": "todo",
            "priority": "high",
            "service": "ci-cd",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    task_id = created["id"]
    assert created["title"] == "Configure Trivy image scan gate"

    # First list hits DB (cached=False)
    list_miss = client.get("/api/v1/tasks")
    assert list_miss.status_code == 200
    assert list_miss.json()["cached"] is False
    assert list_miss.json()["total"] == 1

    # Second list hits cache (cached=True)
    list_hit = client.get("/api/v1/tasks")
    assert list_hit.status_code == 200
    assert list_hit.json()["cached"] is True

    # Update invalidates cache
    patch_resp = client.patch(f"/api/v1/tasks/{task_id}", json={"status": "resolved"})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "resolved"

    list_after_update = client.get("/api/v1/tasks?status=resolved")
    assert list_after_update.status_code == 200
    assert list_after_update.json()["cached"] is False
    assert list_after_update.json()["total"] == 1

    # Summary endpoint
    summary = client.get("/api/v1/tasks/summary").json()
    assert summary["by_status"]["resolved"] == 1
    assert summary["by_priority"]["high"] == 1

    # Delete
    del_resp = client.delete(f"/api/v1/tasks/{task_id}")
    assert del_resp.status_code == 204
    assert client.get(f"/api/v1/tasks/{task_id}").status_code == 404
