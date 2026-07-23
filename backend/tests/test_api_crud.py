import pytest


@pytest.mark.asyncio
async def test_template_crud_roundtrip(client, sample_template_payload):
    create = await client.post("/templates", json=sample_template_payload)
    assert create.status_code == 201
    template = create.json()
    assert template["name"] == sample_template_payload["name"]
    assert len(template["sections"]) == 2

    listed = await client.get("/templates")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    fetched = await client.get(f"/templates/{template['id']}")
    assert fetched.status_code == 200

    updated = await client.put(
        f"/templates/{template['id']}", json={**sample_template_payload, "name": "Renamed"}
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Renamed"

    deleted = await client.delete(f"/templates/{template['id']}")
    assert deleted.status_code == 204
    assert (await client.get(f"/templates/{template['id']}")).status_code == 404


@pytest.mark.asyncio
async def test_provider_create_never_returns_the_api_key(client):
    create = await client.post(
        "/providers",
        json={"name": "Anthropic", "litellm_model": "anthropic/claude-sonnet-5", "api_key": "sk-super-secret"},
    )
    assert create.status_code == 201
    body = create.json()
    assert "api_key" not in body
    assert "encrypted_api_key" not in body

    listed = (await client.get("/providers")).json()
    assert all("api_key" not in p and "encrypted_api_key" not in p for p in listed)


@pytest.mark.asyncio
async def test_project_creation_requires_existing_template(client):
    provider = (
        await client.post("/providers", json={"name": "P1", "litellm_model": "openai/gpt-4o"})
    ).json()

    bad = await client.post(
        "/projects",
        json={
            "name": "Ghost project",
            "template_id": "00000000-0000-0000-0000-000000000000",
            "provider_ids": [provider["id"]],
        },
    )
    assert bad.status_code == 422


@pytest.mark.asyncio
async def test_project_creation_succeeds_with_valid_template_and_providers(client, sample_template_payload):
    template = (await client.post("/templates", json=sample_template_payload)).json()
    provider = (
        await client.post("/providers", json={"name": "P1", "litellm_model": "openai/gpt-4o"})
    ).json()

    created = await client.post(
        "/projects",
        json={
            "name": "Mangoe Homes PRD",
            "template_id": template["id"],
            "retrieval_scope_tags": ["homes"],
            "reconciliation_strategy": "arbitration",
            "provider_ids": [provider["id"]],
            "arbiter_provider_id": provider["id"],
        },
    )
    assert created.status_code == 201
    project = created.json()
    assert project["retrieval_scope_tags"] == ["homes"]

    fetched = await client.get(f"/projects/{project['id']}")
    assert fetched.status_code == 200
