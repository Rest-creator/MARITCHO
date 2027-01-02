from decimal import Decimal

from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import RoleEnum, TradeEnum
from tests.conftest import auth_headers

ORDER_PAYLOAD = {
    "trade": "BUILDING",
    "suburb": "Nkulumane",
    "address": "Site 7, Nkulumane Industrial Area",
    "workers_needed": 2,
    "problem_description": "Need bricklayers for a 2-day wall job.",
}


async def _create_crew(
    client, aggregator, worker_factory, count, trade=TradeEnum.BUILDING, suburb="Nkulumane"
):
    await client.post(
        "/crews/me", json={"name": "Baba Moyo Crew"}, headers=auth_headers(aggregator)
    )
    workers = []
    for _ in range(count):
        w = await worker_factory(trade, suburb)
        add_response = await client.post(
            "/crews/me/members", json={"worker_id": str(w.id)}, headers=auth_headers(aggregator)
        )
        assert add_response.status_code == 201
        accept_response = await client.post(
            f"/crews/memberships/{add_response.json()['id']}/accept", headers=auth_headers(w)
        )
        assert accept_response.status_code == 204
        workers.append(w)

    crew_response = await client.get("/crews/me", headers=auth_headers(aggregator))
    return crew_response.json(), workers


async def _create_order(client, buyer, workers_needed=2):
    payload = {**ORDER_PAYLOAD, "workers_needed": workers_needed}
    response = await client.post("/crew-orders/request", json=payload, headers=auth_headers(buyer))
    assert response.status_code == 201
    return response.json()


async def _create_matched_order(client, buyer, workers_needed=2):
    order = await _create_order(client, buyer, workers_needed)
    await client.get(f"/crew-orders/{order['id']}/matches", headers=auth_headers(buyer))
    return order


async def test_crew_order_request_accepts_optional_geo_fields(client, buyer):
    payload = {
        **ORDER_PAYLOAD,
        "landmark_narrative": "Behind the industrial hardware depot.",
        "latitude": "-20.2050",
        "longitude": "28.5300",
    }

    response = await client.post(
        "/crew-orders/request", json=payload, headers=auth_headers(buyer)
    )

    assert response.status_code == 201
    body = response.json()
    assert body["landmark_narrative"] == payload["landmark_narrative"]
    assert body["latitude"] == "-20.205000"
    assert body["longitude"] == "28.530000"


async def test_crew_order_request_geo_fields_are_optional(client, buyer):
    order = await _create_order(client, buyer)

    assert order["landmark_narrative"] is None
    assert order["latitude"] is None
    assert order["longitude"] is None


async def test_crew_order_matches_returns_qualifying_crew(
    client, buyer, aggregator, worker_factory
):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=3)
    order = await _create_order(client, buyer, workers_needed=2)

    response = await client.get(f"/crew-orders/{order['id']}/matches", headers=auth_headers(buyer))

    assert response.status_code == 200
    candidates = response.json()
    assert len(candidates) == 1
    assert candidates[0]["crew_id"] == crew["id"]
    assert candidates[0]["qualifying_members"] == 3
    assert candidates[0]["total_members"] == 3
    assert candidates[0]["reason"]


async def test_crew_order_excludes_crew_with_too_few_qualifying_members(
    client, buyer, aggregator, worker_factory
):
    await _create_crew(client, aggregator, worker_factory, count=1)
    order = await _create_order(client, buyer, workers_needed=2)

    response = await client.get(f"/crew-orders/{order['id']}/matches", headers=auth_headers(buyer))

    assert response.status_code == 200
    assert response.json() == []


async def test_crew_order_excludes_wrong_trade(client, buyer, aggregator, worker_factory):
    await _create_crew(client, aggregator, worker_factory, count=3, trade=TradeEnum.PLUMBING)
    order = await _create_order(client, buyer, workers_needed=2)

    response = await client.get(f"/crew-orders/{order['id']}/matches", headers=auth_headers(buyer))

    assert response.status_code == 200
    assert response.json() == []


async def test_crew_order_excludes_far_suburb(client, buyer, aggregator, worker_factory):
    # Hillside is ~10.7km from Nkulumane in the seeded suburb coordinates: FAR.
    await _create_crew(client, aggregator, worker_factory, count=3, suburb="Hillside")
    order = await _create_order(client, buyer, workers_needed=2)

    response = await client.get(f"/crew-orders/{order['id']}/matches", headers=auth_headers(buyer))

    assert response.status_code == 200
    assert response.json() == []


async def test_crew_order_quote_splits_into_labor_and_materials(
    client, buyer, aggregator, worker_factory
):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    await client.post(
        f"/crew-orders/{order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(buyer),
    )

    response = await client.post(
        f"/crew-orders/{order['id']}/quote",
        json={"labor_amount": "1500.00", "materials_amount": "600.00"},
        headers=auth_headers(aggregator),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["labor_amount"] == "1500.00"
    assert body["materials_amount"] == "600.00"
    assert body["quote_amount"] == "2100.00"


async def test_crew_order_full_lifecycle_and_ledger(client, buyer, aggregator, worker_factory):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)

    book_response = await client.post(
        f"/crew-orders/{order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(buyer),
    )
    assert book_response.status_code == 200
    assert book_response.json()["status"] == "BOOKED"
    assert book_response.json()["crew_id"] == crew["id"]

    quote_response = await client.post(
        f"/crew-orders/{order['id']}/quote",
        json={"labor_amount": "2000.00", "materials_amount": "0.00"},
        headers=auth_headers(aggregator),
    )
    assert quote_response.status_code == 200
    assert quote_response.json()["status"] == "IN_PROGRESS"

    complete_response = await client.post(
        f"/crew-orders/{order['id']}/complete",
        json={"what_was_done": "Wall built and inspected."},
        headers=auth_headers(buyer),
    )
    assert complete_response.status_code == 200
    assert complete_response.json()["status"] == "COMPLETED"
    assert complete_response.json()["completion_note"] == "Wall built and inspected."

    ledger_response = await client.get(
        f"/crew-orders/{order['id']}/ledger", headers=auth_headers(buyer)
    )
    by_type = {e["entry_type"]: Decimal(e["amount"]) for e in ledger_response.json()}
    assert "DEPOSIT_HELD" not in by_type
    assert by_type["BALANCE_COMMITTED"] == Decimal("2000.00")
    assert by_type["RELEASED"] == Decimal("2000.00")


async def test_book_requires_matched_status(client, buyer, aggregator, worker_factory):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_order(client, buyer, workers_needed=2)  # never matched

    response = await client.post(
        f"/crew-orders/{order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(buyer),
    )

    assert response.status_code == 409


async def test_book_rejects_non_owner_buyer(client, buyer, other_buyer, aggregator, worker_factory):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)

    response = await client.post(
        f"/crew-orders/{order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(other_buyer),
    )

    assert response.status_code == 403


async def test_book_rejects_already_busy_crew(client, buyer, aggregator, worker_factory):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    await client.post(
        f"/crew-orders/{order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(buyer),
    )

    other_order = await _create_matched_order(client, buyer, workers_needed=2)
    response = await client.post(
        f"/crew-orders/{other_order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(buyer),
    )

    assert response.status_code == 409


async def test_quote_requires_crew_lead(
    client, buyer, aggregator, other_aggregator, worker_factory
):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    await client.post(
        f"/crew-orders/{order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(buyer),
    )

    response = await client.post(
        f"/crew-orders/{order['id']}/quote",
        json={"labor_amount": "2000.00", "materials_amount": "0.00"},
        headers=auth_headers(other_aggregator),
    )

    assert response.status_code == 403


async def test_quote_requires_booked_status(client, buyer, aggregator, worker_factory):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    # never booked

    response = await client.post(
        f"/crew-orders/{order['id']}/quote",
        json={"labor_amount": "2000.00", "materials_amount": "0.00"},
        headers=auth_headers(aggregator),
    )

    assert response.status_code == 403


async def test_complete_requires_buyer(client, buyer, aggregator, worker_factory):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    await client.post(
        f"/crew-orders/{order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(buyer),
    )
    await client.post(
        f"/crew-orders/{order['id']}/quote",
        json={"labor_amount": "2000.00", "materials_amount": "0.00"},
        headers=auth_headers(aggregator),
    )

    response = await client.post(
        f"/crew-orders/{order['id']}/complete",
        json={"what_was_done": "Done."},
        headers=auth_headers(aggregator),
    )

    assert response.status_code == 403


async def test_complete_requires_in_progress_status(client, buyer, aggregator, worker_factory):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    await client.post(
        f"/crew-orders/{order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(buyer),
    )
    # never quoted, still BOOKED

    response = await client.post(
        f"/crew-orders/{order['id']}/complete",
        json={"what_was_done": "Done."},
        headers=auth_headers(buyer),
    )

    assert response.status_code == 409


async def test_ledger_hidden_from_unrelated_buyer(
    client, buyer, other_buyer, aggregator, worker_factory
):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    await client.post(
        f"/crew-orders/{order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(buyer),
    )

    response = await client.get(
        f"/crew-orders/{order['id']}/ledger", headers=auth_headers(other_buyer)
    )

    assert response.status_code == 403


async def test_crew_lead_can_view_order_once_booked(client, buyer, aggregator, worker_factory):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    await client.post(
        f"/crew-orders/{order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(buyer),
    )

    response = await client.get(f"/crew-orders/{order['id']}", headers=auth_headers(aggregator))

    assert response.status_code == 200


async def _book(client, buyer, order, crew):
    return await client.post(
        f"/crew-orders/{order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(buyer),
    )


async def test_workers_who_have_not_accepted_are_not_offered_to_clients(
    client, buyer, aggregator, worker_factory
):
    await _create_crew(client, aggregator, worker_factory, count=1)
    invited = await worker_factory(TradeEnum.BUILDING, "Nkulumane")
    await client.post(
        "/crews/me/members", json={"worker_id": str(invited.id)}, headers=auth_headers(aggregator)
    )
    order = await _create_order(client, buyer, workers_needed=2)

    response = await client.get(f"/crew-orders/{order['id']}/matches", headers=auth_headers(buyer))

    assert response.json() == []


async def test_a_crew_that_lost_people_can_not_be_booked(
    client, buyer, aggregator, worker_factory
):
    crew, workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    await client.delete(f"/crews/memberships/{crew['id']}", headers=auth_headers(workers[0]))

    response = await _book(client, buyer, order, crew)

    assert response.status_code == 409


async def test_a_client_is_not_offered_their_own_crew_or_a_frozen_leads_crew(
    client, db_session, buyer, other_buyer, worker_factory
):
    lead = await worker_factory(TradeEnum.BUILDING, "Nkulumane")
    lead.roles = [RoleEnum.WORKER, RoleEnum.BUYER]
    await db_session.commit()
    await client.post("/crews/me", json={"name": "Own crew"}, headers=auth_headers(lead))

    async def found_by(person):
        order = await _create_order(client, person, workers_needed=1)
        matches = await client.get(
            f"/crew-orders/{order['id']}/matches", headers=auth_headers(person)
        )
        return len(matches.json())

    assert await found_by(lead) == 0
    assert await found_by(buyer) == 1

    lead.frozen_at = utcnow()
    await db_session.commit()
    assert await found_by(other_buyer) == 0


async def test_phone_numbers_are_shared_only_once_booked(
    client, buyer, aggregator, worker_factory
):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    url = f"/crew-orders/{order['id']}"

    before = await client.get(url, headers=auth_headers(buyer))
    assert before.json()["contact_phone"] is None

    await _book(client, buyer, order, crew)
    as_buyer = (await client.get(url, headers=auth_headers(buyer))).json()
    as_lead = (await client.get(url, headers=auth_headers(aggregator))).json()
    assert as_buyer["contact_phone"] == aggregator.phone
    assert as_buyer["crew_name"] == "Baba Moyo Crew"
    assert as_lead["contact_phone"] == buyer.phone


async def test_each_side_lists_only_its_own_orders(
    client, buyer, other_buyer, aggregator, other_aggregator, worker_factory
):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)

    async def ids(path, person):
        response = await client.get(path, headers=auth_headers(person))
        assert response.status_code == 200
        return [row["id"] for row in response.json()]

    assert await ids("/crew-orders/mine", buyer) == [order["id"]]
    assert await ids("/crew-orders/mine", other_buyer) == []
    assert await ids("/crew-orders/assigned", aggregator) == []
    await _book(client, buyer, order, crew)
    assert await ids("/crew-orders/assigned", aggregator) == [order["id"]]
    assert await ids("/crew-orders/assigned", other_aggregator) == []


async def test_declining_lets_the_client_book_again(
    client, buyer, aggregator, other_aggregator, worker_factory
):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    await _book(client, buyer, order, crew)
    url = f"/crew-orders/{order['id']}"

    refused = await client.post(f"{url}/decline", headers=auth_headers(other_aggregator))
    assert refused.status_code == 403
    response = await client.post(f"{url}/decline", headers=auth_headers(aggregator))
    assert response.status_code == 204

    detail = (await client.get(url, headers=auth_headers(buyer))).json()
    assert detail["status"] == "MATCHED"
    assert detail["was_declined"] is True
    assert detail["contact_phone"] is None
    # The lead no longer sees the address.
    assert (await client.get(url, headers=auth_headers(aggregator))).status_code == 403

    assert (await _book(client, buyer, order, crew)).status_code == 200
    quote = await client.post(
        f"{url}/quote",
        json={"labor_amount": "700.00", "materials_amount": "0.00"},
        headers=auth_headers(aggregator),
    )
    assert quote.status_code == 200
    ledger = (await client.get(f"{url}/ledger", headers=auth_headers(buyer))).json()
    assert [(row["entry_type"], row["amount"]) for row in ledger] == [
        ("BALANCE_COMMITTED", "700.00"),
    ]
    started = await client.post(f"{url}/decline", headers=auth_headers(aggregator))
    assert started.status_code == 409


async def test_cancel_only_before_a_crew_is_booked(
    client, buyer, other_buyer, aggregator, worker_factory
):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    url = f"/crew-orders/{order['id']}/cancel"

    assert (await client.post(url, headers=auth_headers(other_buyer))).status_code == 403
    cancelled = await client.post(url, headers=auth_headers(buyer))
    assert cancelled.json()["status"] == "CANCELLED"

    booked = await _create_matched_order(client, buyer, workers_needed=2)
    await _book(client, buyer, booked, crew)
    response = await client.post(f"/crew-orders/{booked['id']}/cancel", headers=auth_headers(buyer))
    assert response.status_code == 409


async def test_staff_see_crew_orders_with_both_phone_numbers(
    client, buyer, aggregator, ops_user, worker_factory
):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer, workers_needed=2)
    unbooked = (await client.get("/ops/crew-orders", headers=auth_headers(ops_user))).json()
    assert unbooked[0]["buyer_phone"] == buyer.phone
    assert unbooked[0]["lead_phone"] is None

    await _book(client, buyer, order, crew)
    booked = (await client.get("/ops/crew-orders", headers=auth_headers(ops_user))).json()
    assert booked[0]["lead_phone"] == aggregator.phone
    assert (await client.get("/ops/crew-orders", headers=auth_headers(buyer))).status_code == 403
