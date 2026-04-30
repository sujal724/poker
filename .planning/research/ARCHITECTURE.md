# Architecture Patterns: Multiplayer Poker Platform

**Domain:** Real-time multiplayer poker (n-player, live games, agent training)  
**Researched:** 2026-04-30  
**Confidence:** HIGH (synthesized from modern game server patterns, verified with poker-specific implementations)

---

## Executive Summary

Modern multiplayer poker platforms follow a **distributed, stateful game server architecture** with clear separation between real-time game logic, session management, and persistent state. The architecture uses:

- **Authoritative server** (Rust poker engine) maintaining single source of truth for game state
- **WebSocket layer** for real-time player-to-engine communication
- **Session manager** handling player joins, disconnections, reconnections
- **Load balancer with sticky sessions** routing players at same table to same engine instance
- **Redis/cache layer** for active table state (low-latency reads)
- **Database** for hand histories, player stats, tournament state
- **Agent API** enabling external AI systems to play (observation → decision → action)
- **Optional distributed layer** for multi-table tournaments and scaling beyond single server

The key design principle: **the server is authoritative**. Clients send commands; server validates and broadcasts results. No client-side game logic.

---

## Component Architecture

### 1. Game Engine (Authoritative)

**Owns:** All game logic, table state, hand progression, rule enforcement  
**Technology:** Rust (existing poker-core, poker-engine, poker-abstractions)  
**Inputs:** Player actions, agent decisions  
**Outputs:** State updates (hand snapshots, legal actions, hand results)

**Responsibilities:**
- Maintain table state machine (pre-game → preflop → flop → turn → river → hand complete)
- Validate all player actions (is action legal given abstraction and game rules?)
- Apply actions to state (update pot, stacks, street progression)
- Compute game outcomes (winners, rake, chip distribution)
- Generate snapshots for agents and human players
- Manage all-in logic, side pots, split pots (n-player complexity)

**Key Design:**
- Single instance per table; no parallel processing of same table state
- Deterministic: same action sequence → identical outcome (critical for replays, audits)
- Immutable input contracts (ActionRequest) and output contracts (HandSnapshot, DecisionSnapshot)
- Abstraction-agnostic game loop (action sets configurable via ActionAbstraction)

**Current Status:** Exists in Rust (HUNL-focused); needs generalization to n-player, multi-variant support

---

### 2. Session Manager

**Owns:** Player life cycle, table creation, seating, disconnection/reconnection logic  
**Technology:** Python/Rust, likely integrated with FastAPI layer initially  
**Inputs:** Join/leave requests, reconnection attempts  
**Outputs:** Seat assignments, session tokens, state recovery on reconnect

**Responsibilities:**
- Create tables with configuration (variant, blinds, seat count, abstraction)
- Manage player seating (open seats, wait lists for full tables)
- Issue and validate session tokens (authentication-free for MVP, auth layer deferred)
- Detect disconnections (WebSocket close, timeout)
- Restore player state on reconnection (hand in progress? waiting for action? what was last state sent?)
- Handle player leave (cash out, forfeit pending actions)
- Garbage collect abandoned tables

**Critical Flows:**

**Join Flow:**
1. Player → Join Table API
2. Session Manager: allocate seat, create session token
3. Return: seat assignment, current table state (if hand in progress)
4. Player → WebSocket with token

**Reconnection Flow:**
1. Player → Reconnect API with session token
2. Session Manager: validate token, check if seat still exists, retrieve last known state
3. Return: full table state (all public info + decision if awaiting action)
4. Player → catch up with WebSocket stream

**Leave Flow:**
1. Player → Leave API or WebSocket close
2. Session Manager: mark seat empty, check if table should be abandoned
3. Game Engine: if player was in active hand, force fold or all-in timeout
4. Clean up table if all players gone

**Data Model:**
```
Table {
  id: UUID
  config: TableConfig (variant, blinds, seat_count, abstraction)
  players: [Session] (indexed by seat)
  current_hand: Optional<HandState>
  created_at: Timestamp
}

Session {
  id: UUID (session token)
  seat: int
  user_id: Optional<UUID> (for auth when added)
  player_type: "human" | "agent" | "bot"
  connected: bool
  last_heartbeat: Timestamp
  stack: Chips
  hand: Optional<HoleCards> (hero only sees own cards)
}
```

---

### 3. Network Layer (WebSocket)

**Owns:** Real-time bidirectional communication  
**Technology:** WebSocket (via Socket.io or native), JSON or binary protocol (MessagePack/Protobuf)  
**Inputs:** Player actions, agent decisions  
**Outputs:** State updates, legal action broadcasts, chat/notifications

**Responsibilities:**
- Establish persistent connection per player
- Route messages to correct engine instance (load balancer concern, see below)
- Handle disconnection/reconnection transparently
- Broadcast state changes to all players at table
- Implement heartbeat/ping-pong for connection health
- Rate limiting (prevent action spam)

**Message Protocol (example):**

```json
{
  "type": "action_request",
  "hand_id": "uuid",
  "player_seat": 0,
  "to_call": 100,
  "legal_actions": ["fold", "call", "raise_min_200", "raise_max_500"],
  "position": "button",
  "street": "preflop",
  "timestamp": 1609459200000
}

{
  "type": "action",
  "hand_id": "uuid",
  "seat": 0,
  "action": "raise_200",
  "timestamp": 1609459201000
}

{
  "type": "state_update",
  "hand_id": "uuid",
  "action_count": 1,
  "pot": 250,
  "to_call": [50, 100, 0],
  "committed": [150, 100, 0],
  "street": "preflop",
  "next_to_act": 2
}

{
  "type": "hand_complete",
  "hand_id": "uuid",
  "winners": [0],
  "chips_won": [250],
  "stacks": [500, 350, 450]
}
```

**Latency Strategy:**
- Authoritative server only; no optimistic client prediction (poker is turn-based, not real-time movement)
- However, client may show confirmation animation while server validates
- Server validation must be <100ms for smooth UX (mostly deterministic lookups, not network round trips)

---

### 4. Agent Manager

**Owns:** Interface to external AI systems; translates game state to agent format and vice versa  
**Technology:** Python/Rust, likely as middleware between WebSocket handler and engine  
**Inputs:** DecisionSnapshot (game state), valid action set  
**Outputs:** Action choice from agent policy  
**Communication:** HTTP/gRPC to agent services (local or remote)

**Responsibilities:**
- Convert HandSnapshot (game state) to agent-consumable format (observation)
- Send observation to agent service (local policy, remote API, CFR solver)
- Receive action decision from agent
- Validate action is in legal set (safety check)
- Pass action to engine as if from human player
- Handle agent timeouts gracefully (fold, all-in, random choice)

**Agent API Contract (based on industry practice, e.g., PyPokerEngine):**

**Request (Engine → Agent):**
```json
{
  "hole_card": ["HA", "DA"],
  "round_state": {
    "pot": 200,
    "community_card": ["C4", "D6", "H9"],
    "seats": [
      {"uuid": "seat-0", "stack": 500, "committed": 100},
      {"uuid": "seat-1", "stack": 300, "committed": 50}
    ],
    "you_are_head_of_dealer": true
  },
  "valid_actions": [
    {"action": "fold"},
    {"action": "call", "amount": 50},
    {"action": "raise", "amount": {"min": 100, "max": 300}}
  ]
}
```

**Response (Agent → Engine):**
```json
{
  "action": "raise",
  "amount": 150,
  "reasoning": "Strong hand, +EV vs range"  // Optional, for learning
}
```

**Deployment Patterns:**

1. **Local Policy (fast):** Agent policy as Python module loaded in-process
   - Latency: <5ms
   - Best for: Training, self-play, testing

2. **HTTP/gRPC Service:** Agent as separate microservice
   - Latency: 10-50ms (with local infrastructure)
   - Best for: Scaling agents independently, multi-language support

3. **Remote Solver API:** External service (e.g., CFR solver, cloud ML)
   - Latency: 100-500ms (acceptable for training games, not live)
   - Best for: Optimal play computation, learning

**Timeout Handling:**
- If agent doesn't respond in T seconds (configurable, default 5s for live, 30s for training):
  - Fold (conservative)
  - Call (neutral)
  - All-in (aggressive)
  - Random legal action (for testing)

---

### 5. Persistence Layer

**Owns:** Durable storage of game data, hand histories, player stats  
**Technology:** PostgreSQL/MySQL (hand logs) + optional Redis (cache)  
**Inputs:** Completed hands, player state updates  
**Outputs:** Hand replays, statistics, tournament standings

**Responsibilities:**
- Store completed hands (all actions, outcomes, decision snapshots)
- Maintain player account state (stack size, win/loss record, statistics)
- Track tournament state (player advancing, blind structure, final tables)
- Provide query interfaces for analytics, replays, leaderboards

**Data Model:**

```sql
-- Core tables
tables (
  id UUID PRIMARY KEY,
  variant VARCHAR (e.g., "texas-holdem", "plo"),
  seat_count INT,
  blind_small INT, blind_big INT,
  created_at TIMESTAMP,
  ended_at TIMESTAMP
);

hands (
  id UUID PRIMARY KEY,
  table_id UUID FOREIGN KEY,
  hand_number INT,
  button_seat INT,
  small_blind_seat INT,
  big_blind_seat INT,
  stacks_start JSON,  -- [500, 500] per seat
  stacks_end JSON,
  duration_seconds INT,
  outcome JSON,  -- {winners: [0], chips_won: [250]}
  created_at TIMESTAMP
);

actions (
  id UUID PRIMARY KEY,
  hand_id UUID FOREIGN KEY,
  street VARCHAR,
  seat INT,
  action VARCHAR,
  amount INT,
  committed_total INT,
  action_number INT,
  created_at TIMESTAMP
);

decision_snapshots (
  id UUID PRIMARY KEY,
  hand_id UUID FOREIGN KEY,
  action_id UUID FOREIGN KEY,
  seat INT,
  hole_cards JSON,  -- For agent training
  board JSON,
  pot INT,
  to_call INT,
  stacks JSON,
  legal_actions JSON,
  chosen_action VARCHAR,
  chosen_amount INT,
  agent_id VARCHAR,  -- Track which agent made decision
  created_at TIMESTAMP,
  INDEX (hand_id, seat)
);

-- Tournament/player tracking
players (
  id UUID PRIMARY KEY,
  username VARCHAR UNIQUE,
  email VARCHAR,
  created_at TIMESTAMP
);

player_stats (
  player_id UUID PRIMARY KEY,
  hands_played INT,
  win_rate FLOAT,
  bb_per_hour FLOAT,
  total_chips_won INT,
  updated_at TIMESTAMP
);

tournaments (
  id UUID PRIMARY KEY,
  name VARCHAR,
  buy_in INT,
  status VARCHAR (pending, active, completed),
  start_time TIMESTAMP,
  players JSONB,
  standings JSONB,
  created_at TIMESTAMP
);
```

**Index Strategy:**
- `hands(table_id, created_at)` - for table replay
- `decision_snapshots(hand_id, seat)` - for training pipeline
- `decision_snapshots(agent_id, created_at)` - for agent analysis
- `action(hand_id, action_number)` - for hand reconstruction

**Logging Performance:**
- Asynchronous writes to database (non-blocking game loop)
- Batch inserts for actions (every 5 actions or hand end, whichever first)
- Consider partitioning actions by date for archive tables

---

### 6. Tournament/Admin Backend

**Owns:** Multi-table tournament logic, player advancement, payouts, admin controls  
**Technology:** Python/FastAPI  
**Inputs:** Player registrations, table rebalancing triggers, admin commands  
**Outputs:** Table assignments, standings, payout calculations

**Responsibilities:**

**Tournament Management:**
- Create tournament with configuration (buy-in, blind structure, payouts)
- Register players (track registration time, buy-in chip stacks)
- Manage table assignments (balanced chip stacks, avoid known collusion)
- Monitor eliminations (when player hits 0 chips)
- Rebalance tables (consolidate to fewer tables as players are eliminated)
- Advance players to final table
- Calculate payouts based on finish position

**Admin Controls:**
- Create/destroy tables
- Manually seat/unseat players
- Adjust player stacks (for testing or error recovery)
- View active tables, player counts
- Pause/resume games (for maintenance)
- Ban/suspend players (fraudulent behavior)

**Data Flow:**

```
Tournament Start:
1. Players register → store in tournament.players
2. Initial table assignments → create Table instances
3. Blind levels advance on timer → broadcast to all tables
4. Game loops run independently

Player Elimination:
1. Hand complete: player stack = 0
2. Admin/auto-remove from table
3. Trigger table rebalancing check
   - If table has <2 players → consolidate
   - Move strong players from table A to table B
   - Recreate table B state (same hand progress)

Tournament End:
1. Last player standing
2. Calculate payouts
3. Send to all players
4. Archive tournament state
```

---

### 7. Web Frontend

**Owns:** User interface for human players  
**Technology:** TypeScript/React (SPA)  
**Inputs:** Clicks (bet amount, fold, call), real-time state updates via WebSocket  
**Outputs:** Rendered game state, player controls, chat/social features

**Responsibilities:**
- Display table layout (6-max, 9-max, heads-up)
- Show hole cards (hero only; opponents hidden until showdown)
- Display community cards, pot, stacks
- Show action history (action timeline)
- Provide betting controls (amount slider, quick actions)
- Implement timer for decisions (time bank, all-in clock)
- Reconnection handling (graceful degradation, "reconnecting..." spinner)

**Key UX Patterns:**

1. **State Synchronization:** Component state = server state (not client-predicted)
2. **Latency Mitigation:** Show confirmation animation, disable buttons until server ACKs
3. **Offline Handling:** Display "disconnected" state, buffer actions until reconnected
4. **Responsiveness:** <200ms time bank for fast decisions, visual feedback

---

## Data Flow Diagrams

### Hand Progression (Player → Engine → Broadcast)

```
Player Action Flow:
┌──────────────┐
│   Human at   │
│   Table A    │
└──────┬───────┘
       │ (WebSocket)
       │ { action: "raise", amount: 50 }
       ▼
┌─────────────────────────────────────┐
│    Session Manager (Table A)         │
│  Validates: seat exists, connected   │
└──────┬───────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────┐
│  Game Engine (Table A)               │
│  1. Get ActionRequest (legal actions)│
│  2. Validate action in legal_actions │
│  3. Apply action (update state)      │
│  4. Advance street if needed         │
│  5. Emit: StateUpdate                │
└──────┬───────────────────────────────┘
       │
       ├─── All 3 players ──┐
       │                    │
       ▼                    ▼
   ┌────────┐          ┌────────┐
   │WebSocket          │WebSocket
   │Player 0           │Player 1
   └────────┘          └────────┘
   Display:            Display:
   "Player 1 raised    "You are
    $50"               deciding
                       (raise/call
                        /fold)"
```

**Critical Invariant:** Only the engine updates game state. Players cannot bypass the engine.

---

### Agent Decision Flow (Engine → Agent API → Engine)

```
Agent Turn Flow (Agent is in Seat 1):

Engine generates decision point:
1. Compute ActionRequest (legal actions from abstraction)
2. Serialize as DecisionSnapshot
   - Hole cards: visible
   - Board: visible
   - Stacks: all visible (agent sees full state)
   - Legal actions: ["fold", "call", "raise_min", "raise_max"]

3. Call Agent Manager:
   agent_manager.get_decision(decision_snapshot, timeout=5s)

Agent Manager:
1. Convert DecisionSnapshot → Agent API format
2. POST to Agent Service (local or remote)
3. Parse response: { action: "raise", amount: 200 }
4. Validate: amount in legal range? action in legal set?
5. Return action to Engine

Engine:
1. Apply action as if from human player
2. Continue game loop

Timeout Handling:
If agent doesn't respond in 5s:
- Fold (safest for training)
- Log timeout event
- Continue game
```

---

### Hand Logging and Analytics

```
Hand Completion:
┌────────────────────────────────┐
│  Engine: hand_complete()       │
│  Output: HandSnapshot,         │
│          all DecisionSnapshots  │
└──────┬─────────────────────────┘
       │ (async)
       ▼
┌──────────────────────────────────────┐
│  Persistence Service                 │
│  1. Insert hand record               │
│  2. Batch insert actions (100/hand)  │
│  3. Insert decision_snapshots        │
│  4. Update player_stats (async)      │
└──────┬──────────────────────────────┘
       │
       ├─── analytics/reporting ───┐
       │                           │
       ▼                           ▼
   ┌────────────┐         ┌────────────┐
   │ Hand       │         │ Agent
   │ Replay     │         │ Analysis
   │ (GUI)      │         │ (training)
   └────────────┘         └────────────┘

       Queries:
       - Get all hands for player X in date range
       - Get decision snapshots for street "flop" grouped by position
       - Get agent performance stats (win rate, decision distribution)
```

---

## Build Order and Dependencies

### Critical Path (MVP)

This is the sequence that unblocks the platform:

1. **Game Engine (n-player, generalized)** [Week 1-3]
   - Extend Rust engine from HUNL to full n-player (2-9)
   - Support position-aware logic (button, blinds, order)
   - Validate: heads-up, 6-max, 9-max all work correctly
   - Gate: All downstream systems depend on this

2. **WebSocket + Session Manager** [Week 2-3, parallel]
   - Implement WebSocket server (FastAPI + Socket.io or native WebSocket)
   - Session manager: create table, join seat, leave seat
   - Reconnection logic: validate token, restore state
   - Gate: Human players can join and stay connected

3. **Basic Web Frontend** [Week 3-4, parallel]
   - React SPA: table view, action controls, log display
   - WebSocket integration: send actions, render state updates
   - Timer display, simple UX
   - Gate: Human players can play live

4. **Persistence Layer** [Week 4-5, parallel]
   - Database schema: hands, actions, decision_snapshots
   - Async logging (non-blocking game loop)
   - Basic stats queries
   - Gate: Hand history available for replay/analysis

5. **Agent Manager + Agent API** [Week 5-6, parallel]
   - Decision snapshot export from engine
   - Agent API contract (request/response format)
   - Local agent integration (load policy module, call function)
   - Timeout handling
   - Gate: AI agents can play at tables

6. **Tournament System** [Week 6-8]
   - Multi-table tournament creation
   - Player registration, initial seating
   - Table rebalancing logic
   - Standings and payouts
   - Gate: Tournaments can run with multiple tables

### Parallelizable Work

**Can build in parallel with core game:**
- Web frontend (uses stub APIs initially)
- Persistence layer (can async-write to test DB)
- Agent manager (can stub with random agent)
- Admin tooling

**Cannot parallelize:**
- Game engine (core domain logic, everything depends on contract)
- Session manager needs engine to be functional

### Bottlenecks

1. **Game Engine Contract** - If the engine's action/state API changes, everything downstream breaks. Highest priority for stability.
2. **Network Message Format** - If WebSocket protocol changes after frontend is built, rework required. Lock early.
3. **Database Schema** - Hand logging is append-only; schema changes require migration. Design carefully.

---

## Deployment Topology

### Single-Server (MVP)

```
┌──────────────────────────────────────────┐
│  Single Server (Linux/EC2)               │
│                                          │
│  ┌───────────────────────────────────┐  │
│  │  FastAPI (Python)                 │  │
│  │  - WebSocket handler              │  │
│  │  - Session manager                │  │
│  │  - Admin API                       │  │
│  │  - Static frontend (index.html)    │  │
│  └────────────┬───────────────────────┘  │
│               │                           │
│  ┌────────────▼───────────────────────┐  │
│  │  Poker Engine (Rust, via PyO3)    │  │
│  │  - Game loop per table             │  │
│  │  - ~100 concurrent tables possible │  │
│  └──────────────────────────────────┘  │
│                                          │
│  ┌────────────┬───────────────────────┐  │
│  │ PostgreSQL │    Redis              │  │
│  │ (hands,    │    (active sessions)  │  │
│  │  actions)  │                       │  │
│  └────────────┴───────────────────────┘  │
│                                          │
└──────────────────────────────────────────┘

Constraints:
- Single process, single WebSocket handler thread
- ~10,000 concurrent WebSocket connections typical (limits)
- Game loop rate: 100 iterations/second per table
- Total capacity: 50-100 simultaneous hands, depends on CPU
```

**Cost:** $100-500/month (t3.medium EC2 + RDS micro)

---

### Distributed (Scale)

```
Internet
   ▲
   │
   ▼
┌──────────────────────┐
│  Load Balancer       │
│  (AWS NLB or Nginx)  │
│  Routes by IP hash   │ ◄── Sticky sessions
│  or player_id hash   │     (same player → same server)
└───┬──────────────┬───┘
    │              │
    ▼              ▼
┌─────────┐   ┌─────────┐
│ Server  │   │ Server  │
│ Region  │   │ Region  │
│ us-east │   │ eu-west │
│ (3x)    │   │ (3x)    │
└────┬────┘   └────┬────┘
     │             │
     └─────┬───────┘
           │
           ▼
     ┌──────────────────┐
     │  Shared Database │
     │  (PostgreSQL)    │
     │  (Primary +      │
     │   Replicas)      │
     └──────────────────┘

     ┌──────────────────┐
     │  Redis Cluster   │
     │  (session cache) │
     └──────────────────┘

Per-Server Capacity:
- 10,000 concurrent WebSocket connections
- 100+ simultaneous tables
- 1,000+ actions/second

Cluster Capacity:
- 6 servers × 10K connections = 60K concurrent players
- 6 servers × 100 tables = 600 tables
- ~10K concurrent hands at any time
```

**Cost:** $2K-5K/month (6× t3.large + managed RDS + Redis)

---

### Critical Design for Distributed Setup

1. **Sticky Sessions (Table Affinity)**
   - All players in a table must connect to the same server
   - Load balancer routes by `table_id` or `player_id` hash
   - If a player reconnects, must route to same server (session recovery)
   - **Implementation:** Use IP hash or custom header routing

2. **Shared State**
   - Active game state stays in-process (fast)
   - Session metadata in Redis (fast recovery, visible to all servers)
   - Completed hands in PostgreSQL (durable)
   - Server X has all Table A state; Server Y has no Table A state

3. **Table Rebalancing (Tournaments)**
   - Only needed when consolidating tables due to eliminations
   - Coordinator (e.g., admin backend) initiates:
     1. Pause Table A and Table B
     2. Export state from both
     3. Rebalance player assignments
     4. Create new table configurations
     5. Resume
   - Rare operation (only in tournaments, ~1-2× per tournament)

4. **Failover**
   - If Server A crashes, all players on that server lose connection
   - Reconnection attempt routes to Server B (sticky session remapped)
   - Server B has no game state; must recover from database
   - Recovery: replay hand from action log (slow, but complete)
   - **Better:** Warm standby server for each active table (expensive)
   - **Best:** Accept connection loss, prioritize recovery speed

---

## Scalability Considerations

### Concurrent Players vs Tables vs Actions

| Metric | Single Server | 3-Server Cluster | 10-Server Cluster |
|--------|---------------|------------------|-------------------|
| Concurrent WebSocket connections | 10,000 | 30,000 | 100,000 |
| Simultaneous tables | 100 | 300 | 1,000 |
| Concurrent hands (actions/sec) | 1,000 | 3,000 | 10,000 |
| **Bottleneck** | CPU (Rust engine) | Network I/O | Database writes |

### Optimization Points

1. **Game Engine Performance**
   - Rust is already fast (microseconds per action)
   - Bottleneck: Python ↔ Rust FFI overhead
   - Solution: Batch operations, minimize FFI calls per decision

2. **WebSocket Throughput**
   - Each player sends 1-5 messages/second (action + timeout)
   - Each table broadcasts 5-20 messages/second (state updates)
   - 100 tables × 20 messages = 2,000 messages/sec = manageable
   - Solution: Binary protocol (MessagePack), delta compression

3. **Database Write Load**
   - 100 simultaneous hands × 10 actions/hand/minute = 1,000 writes/min
   - Batching actions (write every 5 actions) = 200 writes/min
   - Still under RDS capacity
   - Solution: Partition by date, async writes, batch inserts

4. **Agent API Latency**
   - If agent latency > 5 seconds, timeout triggers
   - Impacts game flow dramatically
   - Solution: Require agents <2 sec for live play, <30 sec for training

---

## Anti-Patterns to Avoid

### 1. Trusting Client-Side Game Logic
**What:** Client computes legal actions, applies state changes, broadcasts to server
**Why Bad:** Cheating vector; one client error crashes game consistency; hard to debug
**Instead:** Engine only source of truth; client is display layer only

### 2. Synchronous Database Writes in Game Loop
**What:** Every action immediately inserted into database
**Why Bad:** Database latency (5-20ms) → game loop stalls → players see lag
**Instead:** Async writes, batch inserts after hand ends or every 5 actions

### 3. Single WebSocket Handler Thread
**What:** All game logic single-threaded, sequential
**Why Bad:** If one table stalls, all tables stall
**Instead:** Per-table event loop (or per-table thread if Rust), async I/O for database/network

### 4. Sending Full State Every Frame
**What:** On every action, broadcast entire table state (all stacks, cards, pot history)
**Why Bad:** Scales poorly; 100 tables × 20 players × 1KB state = 2MB/sec bandwidth
**Instead:** Delta updates (only changed fields), action events (smaller)

### 5. No Session Validation on Reconnect
**What:** Accept any player claiming a seat without verifying state
**Why Bad:** Allows jumping into wrong table, stealing seat mid-hand
**Instead:** Validate token, check hand state, enforce timeouts

### 6. Agents Can Cheat (See Opponent Cards)
**What:** Send full hand state (including opponent hole cards) to agent
**Why Bad:** Unrealistic; violates information hiding; allows exploitation
**Instead:** Send only legal-to-know information (board, stacks, positions)

### 7. No Timeout for Agent Decisions
**What:** Wait forever for agent response
**Why Bad:** Game hangs if agent service crashes
**Instead:** 5-30 second timeout, fold on timeout, log error

### 8. Slow Synchronization Between Servers (Distributed)
**What:** Game state eventually consistent; servers disagree on current action
**Why Bad:** Player at server A sees different state than player at server B
**Instead:** Sticky sessions make this non-issue (same server = same view)

---

## Agent API Design Deep Dive

Since agents are a core part of the platform, here's the recommended API specification:

### Decision Snapshot Format

```python
@dataclass
class DecisionSnapshot:
    """State observation for agent decision-making"""
    hand_id: str
    action_id: str
    
    # Card information (hero perspective)
    hero_hole_cards: List[str]  # e.g., ["AH", "KD"]
    board_cards: List[str]      # e.g., ["2H", "5C", "9S"]
    
    # Betting state (full visibility for agent)
    pot: int
    to_call: int               # Amount to call current bet
    hero_stack: int            # Your remaining chips
    hero_committed: int        # You've put in pot this hand
    opponent_stacks: List[int] # All opponent stacks
    opponent_committed: List[int] # What opponents committed
    
    # Game context
    seats: int                 # Table size
    hero_seat: int             # Your position (0-indexed)
    button_seat: int           # Button position
    street: str                # "preflop" | "flop" | "turn" | "river"
    
    # Legal actions (from abstraction)
    legal_actions: List[str]   # ["fold", "call", "raise_min_200", "raise_max_500"]
    
    # Metadata
    timestamp: int             # Milliseconds
    agent_type: str            # "human" | "policy" | "solver" | "random"
```

### Agent Service Interface

```python
# Local policy (in-process, fastest)
class LocalPolicy:
    def decide(self, snapshot: DecisionSnapshot) -> Decision:
        """Return (action, amount)"""
        # Load trained model, compute features, forward pass
        return ("raise", 200)

# HTTP endpoint (remote, flexible)
POST /agent/decide
{
  "snapshot": {...}
}
→ 200 OK
{
  "action": "raise",
  "amount": 200,
  "confidence": 0.85,  # Optional
  "reasoning": "Strong hand"  # Optional (for learning displays)
}

# gRPC (low-latency, future)
service PokerAgent {
  rpc Decide(DecisionRequest) returns (DecisionResponse);
}
```

---

## Critical Design Decisions for n-Player Generalization

### 1. Multi-Way Action Complexity

**Challenge:** Heads-up has simple state (2 players, clear action order). Full tables have:
- Multiple players folding in sequence
- Side pots when some players all-in
- Chip distribution across multiple outcomes

**Solution:** Maintain per-street action queue, not pointer-based action order
```rust
// Simplified pseudocode
for street in streets {
    for action_count in 0..max_actions {
        next_to_act = action_order[action_count % num_active]
        request_decision(next_to_act)
        apply_decision()
        if all_but_one_folded || all_in_check(action_order) {
            break
        }
    }
}
```

### 2. Abstraction Per Position

**Challenge:** Preflop action set should vary by position (UTG vs Button different ranges)

**Solution:** ActionAbstraction keyed by (street, position)
```rust
abstraction.actions_for(street="preflop", position="button")
  → ["fold", "call", "raise_100", "raise_300"]
abstraction.actions_for(street="preflop", position="utg")
  → ["fold", "call", "raise_100", "raise_200"]  // Tighter
```

### 3. Side Pot Calculation

**Challenge:** If Player 0 goes all-in for $50, Player 1 for $200, determine who's eligible for each pot

**Solution:** Maintain stack-indexed pots at action time
```rust
struct SidePot {
    amount: Chips,
    eligible_seats: Vec<usize>,  // Only these players can win
}

// After all actions, compute side pots based on all-in amounts
```

---

## Summary: Architecture Decisions for Roadmap

| Decision | Recommendation | Rationale |
|----------|----------------|-----------|
| **Server Authority** | Authoritative server, no client-side game logic | Cheating prevention, consistency, single source of truth |
| **Real-Time Transport** | WebSocket + JSON/MessagePack | Industry standard, browser-native, sufficient latency |
| **Game Engine** | Rust (existing), generalized to n-player | Performance, safety, leverage existing code |
| **Session State** | In-memory (per-server) + Redis (metadata) | Fast reads, sticky sessions handle coherency |
| **Persistence** | PostgreSQL for hand logs, async writes | Durable, queryable, non-blocking |
| **Agent Integration** | HTTP API with timeout fallback | Flexible, decoupled, extensible |
| **Load Balancing** | Sticky sessions (IP hash or session ID) | Simplifies state management, no synchronization overhead |
| **Scaling** | Shared database, per-server table state | Supports up to 10K concurrent, simple failover story |

---

## Sources

- [Gaming Couch Potato: Real-Time Implementation: WebSocket and the Poker Engine](https://www.gamingcouchpotato.co.uk/2026/01/real-time-implementation-websocket-and.html)
- [System Architecture | jiyulei/pokerclient | DeepWiki](https://deepwiki.com/jiyulei/pokerclient/2-system-architecture)
- [What Technology Stack Is Best for Scalable Poker Software Development? | Flowster](https://flowster.app/what-technology-stack-is-best-for-scalable-poker-software-development/)
- [GitHub - floatinghotpot/casino-server: An online poker game server](https://github.com/floatinghotpot/casino-server)
- [How to Build Scalable Backend for Poker Game Apps - SDLC Corp](https://sdlccorp.com/post/how-can-we-build-scalable-backend-architectures-for-poker-game-apps/)
- [Architecture of a Multiplayer Game - Documentation](https://lance-gg.github.io/docs_out/tutorial-overview_architecture.html)
- [Beginning Game Development: Client-Server Architecture | by Lem Apperson | Medium](https://medium.com/@lemapp09/beginning-game-development-client-server-architecture-1b7676d80dea)
- [Mastering Multiplayer Game Architecture: Choosing the Right Approach - Getgud.io](https://www.getgud.io/blog/mastering-multiplayer-game-architecture-choosing-the-right-approach/)
- [Client-Server Game Architecture - Gabriel Gambetta](https://gabrielgambetta.com/client-server-game-architecture.html)
- [Game Server Architecture Basics: A Practical Outline for Building Multiplayer Systems](https://techtidesolutions.com/blog/game-server-architecture-basics/)
- [Efficient Multiplayer Game State Synchronization with Upstash Kafka and Node.js | Upstash Blog](https://upstash.com/blog/kafka-gaming)
- [Mastering Multiplayer Game Engine Synchronization Techniques for Seamless Online Play - Wayline](https://www.wayline.io/blog/multiplayer-game-engine-synchronization-techniques)
- [Multiplayer Sync in 2025: Using WebTransport for Lag-Free Games | Markaicode](https://markaicode.com/webtransport-multiplayer-games-2025/)
- [How does Multiplayer Game sync their state? Part-1 · GitHub](https://gist.github.com/qingwei91/535fa1f6b73062a46d716b741637aa8d)
- [How does Multiplayer Game sync their state? Part 2 | by Qing Wei Lim | Medium](https://medium.com/@qingweilim/how-do-multiplayer-game-sync-their-state-part-2-d746fa303950)
- [Multiplayer Game Development: Complete Networking Guide 2025 | Generalist Programmer](https://generalistprogrammer.com/tutorials/multiplayer-game-development-complete-networking-guide-2025/)
- [Personal Research Notes on Mathematics | How Multi-Table Tournaments (MTTs) Are Implemented](https://en.hiranokworks.com/2025/12/09/mtt-implementation2/)
- [Personal Research Notes on Mathematics | How Multi-Table Tournaments (MTTs) Are Implemented](https://en.hiranokworks.com/2025/11/19/mtt-implementation/)
- [Designing a Distributed System for an Online Multiplayer Game — Architecture (Part 3) | by Sajjad Rad | Medium](https://theredrad.medium.com/designing-a-distributed-system-for-an-online-multiplayer-game-architecture-part-3-f9483ebbe5ac)
- [What are Sticky Sessions in Load Balancing? - GeeksforGeeks](https://www.geeksforgeeks.org/system-design/what-are-sticky-sessions-in-load-balancing/)
- [AWS NLB Sticky Sessions: Setup, Behavior & Pitfalls – Andrew Baker's Technology Blog Posts](https://andrewbaker.ninja/2025/11/06/deep-dive-aws-nlb-sticky-sessions-setup-behavior-and-hidden-pitfalls-stickiness)
- [What Are Sticky Sessions (Session Affinity) and When Should I Avoid Them?](https://www.designgurus.io/course-play/grokking-scalable-systems-for-interviews/doc/what-are-sticky-sessions-session-affinity-and-when-should-i-avoid-them)
- [How to Prevent Cheating in Online Poker | EvenBet Gaming](https://evenbetgaming.com/blog/articles/how-to-prevent-cheating-in-online-poker/)
- [How Online Poker Platforms Use Security Tech to Detect Cheating - Wrestling Attitude](https://www.wrestlingattitude.com/2026/02/online-poker-platforms-security-detect-cheating.html)
- [Software providers race to add AI, anti‑cheat tools and cross‑platform support to new online poker platforms - Kogniz](https://kogniz.com/software-providers-race-to-add-ai-anti-cheat-tools-and-cross-platform-support-to-new-online-poker-platforms/)
- [PokerStars Introduces Revolutionary Anti-Cheating Measures for 2025: New Technology Reshapes Online Poker Security](https://www.deucescracked.com/pokerstars-introduces-revolutionary-anti-cheating-measures-for-2025/)
- [Security Best Practices for Poker Game Development Projects](https://codesfortomorrow.com/blogs/security-best-practices-for-poker-game-development-projects/)
- [How to Develop a Poker Hand History Tracker and Analyzer](https://pokergamedevelopers.com/how-to-develop-a-poker-hand-history-tracker-and-analyzer/)
- [Recording and Describing Poker Hands](https://arxiv.org/html/2312.11753v3)

