from tests.conftest import auth_headers


async def test_aggregator_can_create_crew(client, aggregator):
    response = await client.post(
        "/crews/me", json={"name": "Baba Moyo Crew"}, headers=auth_headers(aggregator)
    )

    assert response.status_code == 201
    body = response.json()
    assert body["lead_id"] == str(aggregator.id)
    assert body["name"] == "Baba Moyo Crew"
    assert body["member_ids"] == []


async def test_buyer_cannot_create_crew(client, buyer):
    response = await client.post(
        "/crews/me", json={"name": "Some Crew"}, headers=auth_headers(buyer)
    )

    assert response.status_code == 403


async def test_aggregator_cannot_create_second_crew(client, aggregator):
    await client.post("/crews/me", json={"name": "First"}, headers=auth_headers(aggregator))

    response = await client.post(
        "/crews/me", json={"name": "Second"}, headers=auth_headers(aggregator)
    )

    assert response.status_code == 409


async def test_get_own_crew_without_one_returns_404(client, aggregator):
    response = await client.get("/crews/me", headers=auth_headers(aggregator))

    assert response.status_code == 404


async def test_aggregator_can_add_worker_member(client, aggregator, worker):
    await client.post("/crews/me", json={"name": "Crew"}, headers=auth_headers(aggregator))

    response = await client.post(
        "/crews/me/members",
        json={"worker_id": str(worker.id)},
        headers=auth_headers(aggregator),
    )

    assert response.status_code == 201
    # Invited, not in the crew until they say yes.
    assert response.json()["member_ids"] == []
    assert response.json()["members"] == [
        {"worker_id": str(worker.id), "display_name": None, "is_accepted": False}
    ]


async def test_cannot_add_non_worker_as_member(client, aggregator, buyer):
    await client.post("/crews/me", json={"name": "Crew"}, headers=auth_headers(aggregator))

    response = await client.post(
        "/crews/me/members",
        json={"worker_id": str(buyer.id)},
        headers=auth_headers(aggregator),
    )

    assert response.status_code == 422


async def test_cannot_add_duplicate_member(client, aggregator, worker):
    await client.post("/crews/me", json={"name": "Crew"}, headers=auth_headers(aggregator))
    await client.post(
        "/crews/me/members",
        json={"worker_id": str(worker.id)},
        headers=auth_headers(aggregator),
    )

    response = await client.post(
        "/crews/me/members",
        json={"worker_id": str(worker.id)},
        headers=auth_headers(aggregator),
    )

    assert response.status_code == 409


async def test_aggregator_can_remove_member(client, aggregator, worker):
    await client.post("/crews/me", json={"name": "Crew"}, headers=auth_headers(aggregator))
    await client.post(
        "/crews/me/members",
        json={"worker_id": str(worker.id)},
        headers=auth_headers(aggregator),
    )

    response = await client.delete(
        f"/crews/me/members/{worker.id}", headers=auth_headers(aggregator)
    )

    assert response.status_code == 200
    assert response.json()["member_ids"] == []


async def test_remove_nonexistent_member_returns_404(client, aggregator, worker):
    await client.post("/crews/me", json={"name": "Crew"}, headers=auth_headers(aggregator))

    response = await client.delete(
        f"/crews/me/members/{worker.id}", headers=auth_headers(aggregator)
    )

    assert response.status_code == 404


async def test_each_aggregator_has_an_independent_crew(
    client, aggregator, other_aggregator, worker
):
    await client.post("/crews/me", json={"name": "Crew A"}, headers=auth_headers(aggregator))
    await client.post("/crews/me", json={"name": "Crew B"}, headers=auth_headers(other_aggregator))
    await client.post(
        "/crews/me/members",
        json={"worker_id": str(worker.id)},
        headers=auth_headers(aggregator),
    )

    crew_id = (await client.get("/crews/me", headers=auth_headers(aggregator))).json()["id"]
    await client.post(f"/crews/memberships/{crew_id}/accept", headers=auth_headers(worker))

    crew_a = await client.get("/crews/me", headers=auth_headers(aggregator))
    crew_b = await client.get("/crews/me", headers=auth_headers(other_aggregator))

    assert crew_a.json()["name"] == "Crew A"
    assert crew_a.json()["member_ids"] == [str(worker.id)]
    assert crew_b.json()["name"] == "Crew B"
    assert crew_b.json()["member_ids"] == []


async def test_a_worker_can_start_a_crew_and_is_its_first_member(client, worker):
    response = await client.post(
        "/crews/me", json={"name": "Moyo Builders"}, headers=auth_headers(worker)
    )

    assert response.status_code == 201
    assert response.json()["member_ids"] == [str(worker.id)]
    # Your own crew isn't something you were invited to.
    memberships = await client.get("/crews/memberships", headers=auth_headers(worker))
    assert memberships.json() == []


async def test_invite_by_phone_then_accept_then_leave(client, aggregator, worker):
    headers = auth_headers(aggregator)
    crew = (await client.post("/crews/me", json={"name": "Crew"}, headers=headers)).json()
    invited = await client.post("/crews/me/members", json={"phone": worker.phone}, headers=headers)
    assert invited.status_code == 201

    mine = await client.get("/crews/memberships", headers=auth_headers(worker))
    assert mine.json() == [
        {"crew_id": crew["id"], "crew_name": "Crew", "lead_name": None, "is_accepted": False}
    ]

    url = f"/crews/memberships/{crew['id']}"
    accepted = await client.post(f"{url}/accept", headers=auth_headers(worker))
    assert accepted.status_code == 204
    roster = await client.get("/crews/me", headers=headers)
    assert roster.json()["member_ids"] == [str(worker.id)]

    assert (await client.delete(url, headers=auth_headers(worker))).status_code == 204
    roster = await client.get("/crews/me", headers=headers)
    assert roster.json()["members"] == []
    assert (await client.delete(url, headers=auth_headers(worker))).status_code == 404


async def test_nobody_can_join_a_crew_uninvited(client, aggregator, worker):
    crew = await client.post("/crews/me", json={"name": "Crew"}, headers=auth_headers(aggregator))

    response = await client.post(
        f"/crews/memberships/{crew.json()['id']}/accept", headers=auth_headers(worker)
    )

    assert response.status_code == 404


async def test_invite_needs_a_known_worker_and_exactly_one_way_to_find_them(
    client, aggregator, worker
):
    headers = auth_headers(aggregator)
    await client.post("/crews/me", json={"name": "Crew"}, headers=headers)
    for body in (
        {},
        {"phone": "+263770000000"},
        {"phone": worker.phone, "worker_id": str(worker.id)},
    ):
        response = await client.post("/crews/me/members", json=body, headers=headers)
        assert response.status_code == 422
