from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from interpretable_poker.rust_bridge import BoundTable


class CreateTableRequest(BaseModel):
    seat_count: int = Field(ge=2, le=9)
    ante: int = Field(default=10, ge=0)
    betting_limit: str = Field(default="no_limit")


class JoinSeatRequest(BaseModel):
    seat: int = Field(ge=0, le=8)


class ApplyActionRequest(BaseModel):
    action: str
    amount: int | None = Field(default=None, ge=1)


@dataclass(slots=True)
class TableSession:
    table_id: str
    table: BoundTable


TABLES: dict[str, TableSession] = {}

app = FastAPI(title="Interpretable Poker")


FRONTEND_HTML = """
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>World-Class Interpretable Poker</title>
    <style>
      :root {
        --felt: #0f5132;
        --felt-deep: #0b3b25;
        --ivory: #f7f1dd;
        --ink: #1c1812;
        --gold: #d4a63a;
        --ruby: #9b2c2c;
      }
      * { box-sizing: border-box; }
      body {
        margin: 0;
        min-height: 100vh;
        font-family: Georgia, "Iowan Old Style", serif;
        color: var(--ivory);
        background:
          radial-gradient(circle at top, rgba(212,166,58,0.18), transparent 30%),
          linear-gradient(160deg, var(--felt) 0%, var(--felt-deep) 65%);
      }
      main {
        max-width: 1100px;
        margin: 0 auto;
        padding: 32px 20px 56px;
      }
      .hero {
        display: grid;
        gap: 20px;
        grid-template-columns: 1.1fr 0.9fr;
        align-items: start;
      }
      .title {
        font-size: clamp(2.2rem, 4vw, 4.6rem);
        line-height: 0.95;
        margin: 0;
        letter-spacing: 0.02em;
      }
      .subtitle {
        color: rgba(247,241,221,0.82);
        font-size: 1.05rem;
        max-width: 60ch;
      }
      .panel {
        background: rgba(10, 21, 15, 0.34);
        border: 1px solid rgba(247,241,221,0.14);
        border-radius: 24px;
        padding: 22px;
        box-shadow: 0 30px 60px rgba(0, 0, 0, 0.18);
        backdrop-filter: blur(12px);
      }
      form, .controls { display: grid; gap: 12px; }
      label { font-size: 0.95rem; color: rgba(247,241,221,0.86); }
      input {
        width: 100%;
        border-radius: 14px;
        border: 1px solid rgba(247,241,221,0.18);
        background: rgba(247,241,221,0.08);
        color: var(--ivory);
        padding: 12px 14px;
        font-size: 1rem;
      }
      button {
        border: 0;
        border-radius: 999px;
        padding: 12px 18px;
        font-size: 0.98rem;
        font-weight: 700;
        cursor: pointer;
        color: var(--ink);
        background: linear-gradient(135deg, var(--gold), #f2d07d);
      }
      .secondary {
        background: rgba(247,241,221,0.12);
        color: var(--ivory);
        border: 1px solid rgba(247,241,221,0.16);
      }
      .layout {
        display: grid;
        gap: 22px;
        grid-template-columns: 340px 1fr 320px;
        margin-top: 24px;
      }
      .table-view {
        min-height: 420px;
        border-radius: 36px;
        background:
          radial-gradient(circle at 50% 30%, rgba(255,255,255,0.06), transparent 35%),
          linear-gradient(180deg, rgba(255,255,255,0.04), transparent 35%),
          linear-gradient(180deg, #166342, #0f5132);
        border: 10px solid #4b2b1f;
        position: relative;
        padding: 24px;
      }
      .seat-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 14px;
      }
      .seat {
        min-height: 88px;
        border-radius: 18px;
        padding: 12px;
        background: rgba(247,241,221,0.08);
        border: 1px solid rgba(247,241,221,0.14);
        transition: transform 160ms ease, border-color 160ms ease, background 160ms ease;
      }
      .seat-card { cursor: pointer; }
      .seat-card:hover {
        transform: translateY(-2px);
        border-color: rgba(242, 208, 125, 0.65);
        background: rgba(247,241,221,0.14);
      }
      .seat strong { display: block; margin-bottom: 6px; }
      .cards {
        display: flex;
        gap: 8px;
        margin-top: 10px;
        flex-wrap: wrap;
      }
      .card-face {
        width: 58px;
        height: 80px;
        padding: 8px;
        border-radius: 14px;
        background: linear-gradient(180deg, #fffdf8, #efe6d1);
        color: #231910;
        font-weight: 700;
        box-shadow:
          inset 0 0 0 1px rgba(35, 25, 16, 0.12),
          0 10px 20px rgba(0, 0, 0, 0.16);
        display: grid;
        grid-template-rows: auto 1fr auto;
      }
      .card-face.red { color: #b42318; }
      .card-corner {
        font-size: 0.88rem;
        line-height: 1;
      }
      .card-pip {
        display: grid;
        place-items: center;
        font-size: 1.55rem;
      }
      .card-corner.bottom {
        transform: rotate(180deg);
        justify-self: end;
      }
      .board-strip {
        display: flex;
        gap: 10px;
        margin-bottom: 18px;
        flex-wrap: wrap;
      }
      .meta {
        display: flex;
        gap: 12px;
        flex-wrap: wrap;
        margin: 16px 0;
      }
      .chip {
        padding: 8px 12px;
        border-radius: 999px;
        background: rgba(247,241,221,0.09);
        border: 1px solid rgba(247,241,221,0.12);
      }
      pre {
        white-space: pre-wrap;
        word-break: break-word;
        background: rgba(10, 21, 15, 0.42);
        padding: 14px;
        border-radius: 18px;
        color: #f6ebc7;
      }
      #action-panel { display: grid; gap: 12px; }
      .action-buttons {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
      }
      .action-buttons button {
        min-width: 110px;
      }
      .custom-raise {
        display: grid;
        grid-template-columns: 1fr auto;
        gap: 10px;
      }
      #status-banner {
        margin-top: 16px;
        border-radius: 16px;
        padding: 12px 14px;
        background: rgba(242, 208, 125, 0.14);
        border: 1px solid rgba(242, 208, 125, 0.26);
        color: #f6ebc7;
      }
      .seat-tag {
        display: inline-block;
        margin-top: 8px;
        padding: 5px 9px;
        border-radius: 999px;
        font-size: 0.82rem;
        background: rgba(247,241,221,0.1);
      }
      @media (max-width: 860px) {
        .hero, .layout { grid-template-columns: 1fr; }
      }
    </style>
  </head>
  <body>
    <main>
      <section class="hero">
        <div>
          <p style="letter-spacing:0.2em;text-transform:uppercase;color:#f2d07d;margin-bottom:12px;">Playable Table Studio</p>
          <h1 class="title">World-Class Interpretable Poker</h1>
          <p class="subtitle">
            Spin up a table for 2 to 9 human players and agents, seat participants,
            and start hands on top of the Rust-backed game engine.
          </p>
        </div>
        <div class="panel">
          <form id="table-form">
            <label>Seat count
              <input id="seatCount" type="number" min="2" max="9" value="4" />
            </label>
            <label>Ante
              <input id="anteAmount" type="number" min="0" step="1" value="10" />
            </label>
            <label>Betting limit
              <select id="bettingLimit">
                <option value="no_limit" selected>No limit</option>
                <option value="pot_limit">Pot limit</option>
              </select>
            </label>
            <button type="submit">Create Table</button>
          </form>
          <div class="controls" style="margin-top:14px;">
            <button id="startButton" class="secondary" type="button">Start Hand</button>
          </div>
          <div id="status-banner">Create a table, then click any open seat on the felt to join it.</div>
        </div>
      </section>

      <section class="layout">
        <div class="panel">
          <div class="meta">
            <span class="chip" id="tableIdChip">No table yet</span>
            <span class="chip" id="streetChip">Street: --</span>
            <span class="chip" id="potChip">Pot: --</span>
            <span class="chip" id="limitChip">Limit: --</span>
            <span class="chip" id="anteChip">Ante: --</span>
          </div>
          <pre id="snapshotView">Create a table to begin.</pre>
        </div>

        <div class="table-view">
          <div class="board-strip" id="boardStrip"></div>
          <div class="seat-grid" id="seatGrid"></div>
        </div>

        <div class="panel" id="action-panel">
          <h2 style="margin-top:0;">Live Action</h2>
          <div class="meta">
            <span class="chip" id="actorChip">Actor: --</span>
            <span class="chip" id="toCallChip">To call: --</span>
            <span class="chip" id="minRaiseChip">Min raise: --</span>
            <span class="chip" id="maxRaiseChip">Max raise: --</span>
          </div>
          <div class="action-buttons" id="actionButtons"></div>
          <div class="custom-raise">
            <input id="customAmount" type="number" min="1" step="1" value="300" />
            <button id="customRaiseButton" type="button">Custom Raise</button>
          </div>
          <pre id="requestView">No current request.</pre>
        </div>
      </section>
    </main>

    <script>
      let currentTableId = null;

      function setStatus(message) {
        document.getElementById('status-banner').textContent = message;
      }

      function renderState(state) {
        document.getElementById('tableIdChip').textContent = currentTableId ? `Table: ${currentTableId}` : 'No table yet';
        document.getElementById('streetChip').textContent = `Street: ${state?.street ?? '--'}`;
        document.getElementById('potChip').textContent = `Pot: ${state?.pot_size ?? '--'}`;
        document.getElementById('limitChip').textContent = `Limit: ${state?.betting_limit ?? '--'}`;
        document.getElementById('anteChip').textContent = `Ante: ${state?.ante ?? '--'}`;
        document.getElementById('snapshotView').textContent = JSON.stringify(state ?? {}, null, 2);
        const boardStrip = document.getElementById('boardStrip');
        boardStrip.innerHTML = '';
        for (const cardText of (state?.board_cards ?? [])) {
          const node = renderCard(cardText);
          boardStrip.appendChild(node);
        }

        const seatGrid = document.getElementById('seatGrid');
        seatGrid.innerHTML = '';
        const seatCount = state?.seat_count ?? 0;
        const playersBySeat = new Map((state?.players ?? []).map((player) => [player.seat, player]));

        for (let seat = 0; seat < seatCount; seat += 1) {
          const player = playersBySeat.get(seat);
          const card = document.createElement('article');
          card.className = 'seat seat-card';
          const cards = (player?.hole_cards ?? []).map((cardText) => renderCardMarkup(cardText)).join('');
          card.innerHTML = player
            ? `<strong>Seat ${seat}</strong><span>Stack ${player.stack}</span><br/><span>Commitment ${player.commitment}</span><span class="seat-tag">Occupied</span><div class="cards">${cards}</div>`
            : `<strong>Seat ${seat}</strong><span>Open seat</span><span class="seat-tag">Click to join</span>`;
          if (!player && currentTableId) {
            card.addEventListener('click', async () => {
              const response = await fetch(`/api/tables/${currentTableId}/join`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ seat }),
              });
              if (!response.ok) {
                const error = await response.text();
                setStatus(`Could not join seat ${seat}: ${error}`);
                return;
              }
              setStatus(`Joined seat ${seat}. Add more players or start the hand.`);
              renderState(await response.json());
            });
          } else if (player) {
            card.style.cursor = 'default';
          }
          seatGrid.appendChild(card);
        }
      }

      function suitInfo(code) {
        const suit = code.at(-1);
        if (suit === 'h') return { symbol: '♥', red: true };
        if (suit === 'd') return { symbol: '♦', red: true };
        if (suit === 'c') return { symbol: '♣', red: false };
        return { symbol: '♠', red: false };
      }

      function renderCardMarkup(cardText) {
        const rank = cardText.slice(0, -1);
        const suit = suitInfo(cardText);
        const klass = suit.red ? 'card-face red' : 'card-face';
        return `
          <div class="${klass}">
            <div class="card-corner">${rank}${suit.symbol}</div>
            <div class="card-pip">${suit.symbol}</div>
            <div class="card-corner bottom">${rank}${suit.symbol}</div>
          </div>
        `;
      }

      function renderCard(cardText) {
        const wrapper = document.createElement('div');
        wrapper.innerHTML = renderCardMarkup(cardText).trim();
        return wrapper.firstElementChild;
      }

      function renderRequest(request) {
        document.getElementById('actorChip').textContent = `Actor: ${request?.actor ?? '--'}`;
        document.getElementById('toCallChip').textContent = `To call: ${request?.to_call ?? '--'}`;
        document.getElementById('minRaiseChip').textContent = `Min raise: ${request?.min_raise ?? '--'}`;
        document.getElementById('maxRaiseChip').textContent = `Max raise: ${request?.max_raise ?? '--'}`;
        document.getElementById('requestView').textContent = JSON.stringify(request ?? {}, null, 2);
        const actionButtons = document.getElementById('actionButtons');
        actionButtons.innerHTML = '';
        for (const action of (request?.legal_actions ?? [])) {
          const button = document.createElement('button');
          button.type = 'button';
          button.className = 'secondary';
          button.textContent = action;
          button.addEventListener('click', async () => applyNamedAction(action));
          actionButtons.appendChild(button);
        }
      }

      async function applyNamedAction(action, amount = null) {
        const body = amount === null ? { action } : { action, amount };
        const response = await fetch(`/api/tables/${currentTableId}/action`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        });
        if (!response.ok) {
          setStatus(`Could not apply ${action}.`);
          return;
        }
        const payload = await response.json();
        renderState(payload);
        renderRequest(payload.request);
        setStatus(amount === null ? `Applied action: ${action}` : `Applied action: ${action} ${amount}`);
      }

      async function createTable(event) {
        event.preventDefault();
        const seatCount = Number(document.getElementById('seatCount').value);
        const ante = Number(document.getElementById('anteAmount').value);
        const bettingLimit = document.getElementById('bettingLimit').value;
        const response = await fetch('/api/tables', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ seat_count: seatCount, ante, betting_limit: bettingLimit }),
        });
        const payload = await response.json();
        currentTableId = payload.table_id;
        renderState(payload.state);
        renderRequest(null);
        setStatus(`Created table ${currentTableId}. Click open seats on the felt to join players.`);
      }

      async function startHand() {
        if (!currentTableId) {
          setStatus('Create a table first.');
          return;
        }
        const response = await fetch(`/api/tables/${currentTableId}/start`, { method: 'POST' });
        if (!response.ok) {
          setStatus('Need at least two seated players before starting a hand.');
          return;
        }
        renderState(await response.json());
        const requestResponse = await fetch(`/api/tables/${currentTableId}/request`);
        renderRequest(await requestResponse.json());
        setStatus('Hand started. Use the action buttons to keep the game moving.');
      }

      document.getElementById('table-form').addEventListener('submit', createTable);
      document.getElementById('startButton').addEventListener('click', startHand);
      document.getElementById('customRaiseButton').addEventListener('click', async () => {
        if (!currentTableId) {
          setStatus('Create a table first.');
          return;
        }
        const amount = Number(document.getElementById('customAmount').value);
        if (!Number.isFinite(amount) || amount <= 0) {
          setStatus('Enter a positive custom raise amount.');
          return;
        }
        const request = JSON.parse(document.getElementById('requestView').textContent || '{}');
        if (request.min_raise && amount < request.min_raise) {
          setStatus(`Raise must be at least ${request.min_raise}.`);
          return;
        }
        if (request.max_raise && amount > request.max_raise) {
          setStatus(`Raise cannot exceed ${request.max_raise} on this table.`);
          return;
        }
        await applyNamedAction('raise', amount);
      });
    </script>
  </body>
</html>
"""


def _get_table(table_id: str) -> TableSession:
    session = TABLES.get(table_id)
    if session is None:
        raise HTTPException(status_code=404, detail="table not found")
    return session


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return FRONTEND_HTML


@app.post("/api/tables")
def create_table(request: CreateTableRequest) -> dict:
    if request.betting_limit == "pot_limit":
        table = BoundTable.pot_limit(request.seat_count, request.ante)
    else:
        table = BoundTable.no_limit(request.seat_count, request.ante)
    table_id = uuid4().hex[:10]
    TABLES[table_id] = TableSession(table_id=table_id, table=table)
    return {"table_id": table_id, "state": table.public_state()}


@app.post("/api/tables/{table_id}/join")
def join_table(table_id: str, request: JoinSeatRequest) -> dict:
    session = _get_table(table_id)
    session.table.join_seat(request.seat)
    return session.table.public_state()


@app.post("/api/tables/{table_id}/start")
def start_table(table_id: str) -> dict:
    session = _get_table(table_id)
    session.table.start_hand()
    return session.table.public_state()


@app.get("/api/tables/{table_id}/request")
def current_request(table_id: str) -> dict:
    session = _get_table(table_id)
    return session.table.current_request()


@app.post("/api/tables/{table_id}/action")
def apply_action(table_id: str, request: ApplyActionRequest) -> dict:
    session = _get_table(table_id)
    session.table.apply_action(request.action, request.amount)
    state = session.table.public_state()
    state["request"] = session.table.current_request()
    return state
