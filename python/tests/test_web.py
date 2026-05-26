from fastapi.testclient import TestClient

from interpretable_poker.web.app import app


def test_frontend_shell_loads() -> None:
    client = TestClient(app)

    response = client.get("/")

    assert response.status_code == 200
    assert "World-Class Interpretable Poker" in response.text
    assert "table-form" in response.text
    assert "action-panel" in response.text
    assert "status-banner" in response.text
    assert "seat-card" in response.text


def test_can_create_join_and_start_a_multiplayer_table() -> None:
    client = TestClient(app)

    create_response = client.post("/api/tables", json={"seat_count": 4})
    table_id = create_response.json()["table_id"]

    join_response = client.post(f"/api/tables/{table_id}/join", json={"seat": 0})
    assert join_response.status_code == 200

    join_response = client.post(f"/api/tables/{table_id}/join", json={"seat": 1})
    assert join_response.status_code == 200

    start_response = client.post(f"/api/tables/{table_id}/start")
    state = start_response.json()

    assert state["hand_id"] == 1
    assert state["seat_count"] == 4
    assert state["street"] == "preflop"
    assert state["ante"] == 10
    assert state["betting_limit"] == "no_limit"
    assert len(state["players"]) == 2
    assert len(state["players"][0]["hole_cards"]) == 2
    assert state["players"][0]["hole_cards"] != state["players"][1]["hole_cards"]


def test_can_fetch_current_request_and_apply_action() -> None:
    client = TestClient(app)

    create_response = client.post("/api/tables", json={"seat_count": 2})
    table_id = create_response.json()["table_id"]
    client.post(f"/api/tables/{table_id}/join", json={"seat": 0})
    client.post(f"/api/tables/{table_id}/join", json={"seat": 1})
    client.post(f"/api/tables/{table_id}/start")

    request_response = client.get(f"/api/tables/{table_id}/request")
    request_payload = request_response.json()

    assert request_payload["actor"] == 0
    assert "call" in request_payload["legal_actions"]

    action_response = client.post(
        f"/api/tables/{table_id}/action",
        json={"action": "call"},
    )
    action_payload = action_response.json()

    assert action_payload["pot_size"] == 270
    assert action_payload["players"][0]["commitment"] == 100


def test_can_apply_custom_raise_amount() -> None:
    client = TestClient(app)

    create_response = client.post("/api/tables", json={"seat_count": 2})
    table_id = create_response.json()["table_id"]
    client.post(f"/api/tables/{table_id}/join", json={"seat": 0})
    client.post(f"/api/tables/{table_id}/join", json={"seat": 1})
    client.post(f"/api/tables/{table_id}/start")

    action_response = client.post(
        f"/api/tables/{table_id}/action",
        json={"action": "raise", "amount": 725},
    )
    payload = action_response.json()

    assert payload["pot_size"] == 895
    assert payload["players"][0]["commitment"] == 725


def test_round_progresses_to_flop_and_reveals_board_cards() -> None:
    client = TestClient(app)

    create_response = client.post("/api/tables", json={"seat_count": 2})
    table_id = create_response.json()["table_id"]
    client.post(f"/api/tables/{table_id}/join", json={"seat": 0})
    client.post(f"/api/tables/{table_id}/join", json={"seat": 1})
    client.post(f"/api/tables/{table_id}/start")

    client.post(f"/api/tables/{table_id}/action", json={"action": "call"})
    action_response = client.post(f"/api/tables/{table_id}/action", json={"action": "call"})
    payload = action_response.json()

    assert payload["street"] == "flop"
    assert len(payload["board_cards"]) == 3
