# Poker Platform Pitfalls

**Domain:** Multiplayer real-time poker training platform with AI agent support
**Researched:** 2026-04-30
**Overall confidence:** MEDIUM-HIGH (WebSearch validated with official poker rules documentation)

## Critical Pitfalls

Mistakes that cause complete rewrites, financial loss, or security/fairness violations.

### Pitfall 1: Simultaneous All-In Action Race Conditions

**What goes wrong:**
Multiple players go all-in at precisely the same moment. The server doesn't atomically capture the betting round state. Race conditions cause:
- Inconsistent pot calculations across client/server
- Some clients see different action sequences (A all-in → B all-in vs B all-in → A all-in)
- Side pot mismatch: Player A can win side pot but doesn't have it reflected
- Phantom chips appear or disappear during hand resolution

**Why it happens:**
- Betting logic processes actions sequentially but receives them near-simultaneously from the network
- No atomic transaction wrapping the entire action → state update → broadcast cycle
- Different clients may commit actions in different orders if server doesn't serialize

**Consequences:**
- Hand results differ between players (player sees they won, but server says they lost)
- Chip counts diverge across clients, require manual correction
- Players lose trust in fairness; platform develops "rigged" reputation
- Debugging is nightmare: hand replays can't reproduce the divergence without exact timing

**Prevention:**
- **Serialized action queue:** All actions enter a FIFO queue before state mutation. Server processes one action at a time, atomically updating state → pot calculations → broadcasting result
- **Idempotent messages:** Each action includes a sequence number. If duplicate arrives, it's silently ignored
- **Transactional side pot logic:** Side pot calculation happens as single atomic operation after ALL betting rounds complete (not incrementally)
- **Immutable action log:** Every action persists to disk before broadcast; enables replay verification

**Detection:**
- "Pot mismatch" warnings in logs (running total != sum of side pots)
- Client-side validation: players can verify hand math against action log
- Integration tests with simultaneous action submission at sub-millisecond intervals

**Phase to catch:**
- **Phase 2 (Multiplayer Core):** Implement action serialization before live tables go live
- **Phase 3 (Testing):** Stress test with deliberate race condition simulations

---

### Pitfall 2: Network Latency Causes Out-of-Order Message Delivery

**What goes wrong:**
Player B's check arrives at server before Player A's check, even though A acted first. Server executes actions in wrong sequence:
- Raise from B is processed before A's check, invalidating B's raise
- Side effects (pot calculations, action availability) depend on order
- Client shows "Invalid action" error after player already committed mentally
- Game hangs waiting for action that server thinks already happened

**Why it happens:**
- UDP-style or unordered delivery can arrive out-of-sequence
- Server doesn't enforce per-player action sequence numbers
- Assumption that network preserves order (true for TCP, not guaranteed across distributed systems)

**Consequences:**
- Game becomes unplayable during high latency periods (common in international play)
- Action sequences become non-deterministic (same seed produces different outcomes depending on network timing)
- Replaying hands becomes impossible

**Prevention:**
- **Sequence numbers per player:** Each action includes `(player_id, action_sequence)`. Server rejects or reorders out-of-sequence actions
- **TCP or ordered transport:** Use TCP (guarantees ordering) or implement ordering layer atop UDP
- **Action acknowledgments:** Client waits for server ACK before accepting next input from player
- **Deterministic action commit:** Record timestamp when action is committed at server, use that for ordering, not client timestamp

**Detection:**
- Logs show action sequence gaps: `Player 1: seq [1,2,4]` (missing 3)
- Client receives "invalid action" during normal gameplay
- Integration tests with network reorder simulation

**Phase to catch:**
- **Phase 2 (Multiplayer Core):** Implement from day one; critical before single live hand
- **Phase 3 (Testing):** Chaos test with Clumsy.io or equivalent to inject latency/reordering

---

### Pitfall 3: Side Pot Calculation Bugs in Multi-Way All-Ins

**What goes wrong:**
Three players go all-in at different stacks. Side pots are calculated incorrectly:
- Player A: $100 all-in, Player B: $250 all-in, Player C: $400 all-in
- Incorrect calculation: Main pot $300, Side pot $450 instead of Main $300, Side A $150, Side B $150
- Player A can't win Side pots even if they best hand
- Winner determination fails: showdown logic doesn't match pot structure

**Why it happens:**
- Side pot logic is complex; easy to miss edge cases
- Implementation doesn't handle arbitrary number of all-ins
- Debugging is hard: specific stack combinations (e.g., $100, $250, $400) expose bugs

**Consequences:**
- Chips leak out of system (main pot pays more than it should)
- Players are cheated; hand results are unfair
- Financial audit becomes impossible

**Prevention:**
- **Explicit pot layer model:** Store pots as explicit array: `[{amount, eligible_players}, ...]`. Never calculate on-the-fly
- **Layer-by-layer construction:** For each all-in amount (sorted): calculate new pot layer, add to array
- **Comprehensive test matrix:**
  ```
  - Single all-in
  - Two all-ins (A < B, A > B)
  - Three+ all-ins
  - All-in with no call (no side pots)
  - Folded players excluded from side pots
  ```
- **Reference implementation:** Cross-validate with well-known library (e.g., PokerEval side pot calculator) for correctness

**Detection:**
- Unit tests for all stack combinations (automated)
- "Pot mismatch" alerts in logs
- Manual audit: sum(all_pots) == total chips committed

**Phase to catch:**
- **Phase 1 (Engine):** Write exhaustive side pot tests before any multiplayer
- **Phase 3 (Testing):** Fuzzing with random stack configurations

---

### Pitfall 4: Player Disconnection Causes Game Freeze or Unfair Decision

**What goes wrong:**
Player A disconnects mid-action. Server doesn't know if it's network hiccup (50ms) or permanent (connection dropped). Options:
- **Freezes game:** Everyone waits, table stalls, other players rage-quit
- **Forfeits automatically:** Player loses hand unfairly (had good equity)
- **Allows reconnect too generously:** Player exploits: disconnect to get free think time, reconnect when decision is made (fishing for info)

**Why it happens:**
- Disconnect/timeout logic is not defined clearly
- No distinction between temporary network lag and permanent disconnection
- Recovery mechanism isn't tested under realistic network conditions

**Consequences:**
- Bad UX: players stuck in unresponsive tables
- Unfair play: disconnects can be exploited
- Tournament integrity fails if disconnects are handled inconsistently

**Prevention:**
- **Graceful timeout with escalation:**
  - 5-10s: Client disconnects, server waits for reconnect (shows "Reconnecting..." UI)
  - 15-30s: Force-fold the hand if action is pending; allow rejoin post-hand
  - 5+ minutes: Permanent disconnect, remove from table, chip distribution determined by tournament rules
- **Persistent session tokens:** Player can reconnect and restore exact table state with single token (not password)
- **Action timer is absolute:** If timeout expires, action is forced (fold or check) immediately; no waiting for TCP
- **Reconnection integrity:** When player rejoins, they see the exact game state they left (hand replay if needed)

**Detection:**
- Logs show "timeout waited 45s for action" (violation of rules)
- Manual testing: kill network at random points, verify behavior
- Integration tests with real WebSocket disconnection simulation

**Phase to catch:**
- **Phase 2 (Multiplayer Core):** Timeout/reconnect logic before first live hand
- **Phase 3 (Testing):** Network chaos tests (kill/restart connections during action)

---

### Pitfall 5: Card Dealing Randomness Vulnerability

**What goes wrong:**
Card dealing is deterministic or guessable:
- Seed based on time-of-day: Attacker predicts hand at 14:00:00.001
- Seed includes only player count (4 players): Attacker pre-generates all possible seeds
- Python `random.Random()` seeded poorly: Entire future deck is predictable from first few cards
- No hash commitment: Server can change card order post-hoc to favor certain outcome

**Why it happens:**
- Developer assumes RNG is "good enough" (it's not for adversarial setting)
- No cryptographic randomness used
- No pre-commitment to cards before action begins

**Consequences:**
- Specific players are favored consistently (provable collusion)
- Platform is unhackable; players discover exploit, platform becomes unusable
- Legal liability if real money ever involved

**Prevention:**
- **Cryptographic RNG:** Use `secrets` module (Python) or equivalent, not `random`
- **Committed dealing:** Before hand starts, hash the deck: `commit = SHA256(deck + seed)`. After hand, reveal `deck + seed`, everyone verifies hash
  - Optional: Private server seed + public client seed, both committed pre-flop
- **Seed sources:** Combine high-entropy sources: time, random bytes, hardware entropy
- **Verifiable shuffles:** Deck shuffle uses documented algorithm (Fisher-Yates); code is public and reviewable
- **Test seed reproducibility:** Lock down RNG so test hands are repeatable (for other tests), but production uses true randomness

**Detection:**
- Card distribution analysis: Are certain hands over/under-represented?
- Entropy analysis: Seed predictor tool can't predict future cards from history
- Code review: All RNG calls use `secrets`, not `random`

**Phase to catch:**
- **Phase 1 (Engine):** Swap out `random` for `secrets` immediately
- **Phase 2 (Multiplayer):** Implement seed commitment before live play
- **Phase 3 (Testing):** Entropy audit before launch

---

### Pitfall 6: Incomplete Hand History / Decision Logging

**What goes wrong:**
Player disputes outcome. You check hand history and find:
- Actions are logged, but amounts are missing (was it a min-raise or pot-sized raise?)
- Blind structure is not logged (was SB $1 or $2?)
- Decisions are missing ("Agent said fold" but no state context)
- No timestamp for action → can't determine timeout or latency
- Missing board cards (3 logged, but was it flop or river?)

**Why it happens:**
- Logging is ad-hoc ("log when something important happens")
- Decision logging is separate from action logging; they can diverge
- Hand history is populated post-hoc instead of at decision time

**Consequences:**
- Impossible to debug game divergence (client says X, server says Y)
- Agent training can't learn from incomplete histories (missing state context)
- Hand replays are inaccurate; tournament rulings are subjective
- Audit trails are useless

**Prevention:**
- **Atomic decision logging:** When agent/player receives state snapshot, append to log immediately with timestamp
  - Log structure: `{timestamp, player_id, game_state_hash, available_actions, chosen_action, action_amount, next_state_hash}`
- **Immutable log:** Hand history is append-only; once written, not editable
- **Blind structure in hand context:** Store at hand start: `{sb_amount, bb_amount, ante}` as part of hand header
- **Board card tracking:** Log each board update: `{street, cards_added, cards_removed}`
- **Integrity verification:** Replay log from start state, verify it produces final state
- **Agent state export:** Agent decision includes exact `GameState` object that was sent to agent (not reconstructed later)

**Detection:**
- "Hand history player can't read" (missing fields error)
- Replay hash mismatch: replay produces different state hash than logged
- Missing decision logs when agent was involved
- Unit test: every action must produce hand history entry

**Phase to catch:**
- **Phase 2 (Multiplayer):** Implement logging schema before agents join
- **Phase 3 (Testing):** Enforce 100% replay success rate
- **Phase 4 (AI Integration):** Ensure all agent decisions are logged with exact state

---

### Pitfall 7: Table State Divergence Between Client and Server

**What goes wrong:**
Player sees their chip count as $500, but server says $300. Results:
- Player bets confidently, server rejects as overbet
- Tournament standings show wrong buy-in levels
- Hand calculations use different stacks (different all-in situations)

This happens in multi-table scenarios when player moves between tables:
- Player is removed from Table A, not yet added to Table B
- Player's chips are "in flight" (2-3 seconds during transfer)
- If query leaderboard during transfer, chip count is $0

**Why it happens:**
- Client caches state locally; server updates are delayed/lost
- Chip movement between tables is not atomic
- No periodic full-state sync to detect divergence

**Consequences:**
- Chip leaks (chips lost during transfer)
- Unfair play (player doesn't know their actual stack)
- Tournament integrity (standings are wrong)

**Prevention:**
- **Server as source of truth:** Client displays only what server says (no optimistic updates to chips)
- **Atomic table transfers:** Move chips in transaction: `REMOVE from TableA + ADD to TableB` happens in same DB operation
- **Periodic sync:** Every 10-30s, server sends full state (chips, position, pending action). Client verifies it matches cache
- **Divergence detection:** If mismatch detected, client asks server for authoritative state
- **Versioned state:** Each state update has version number. Client only applies newer versions

**Detection:**
- Client-server chip count mismatch (log alert)
- Chip audit: sum(all_players.chips) != table_bankroll
- Integration test: transfer player between tables, verify no chip loss

**Phase to catch:**
- **Phase 2 (Multiplayer Core):** Implement full-state sync before any table transfer
- **Phase 3 (Testing):** Chaos test: kill/restart connections during table transfer

---

## Moderate Pitfalls

Mistakes that cause bugs, unfairness, or game break (not complete rewrite).

### Pitfall 8: Action Order Bugs in Multi-Way Scenarios

**What goes wrong:**
In a 3-way pot with different positions:
- UTG (under-the-gun) bets
- Button folds
- Small blind checks (should be able to act, but wasn't offered action)

Or preflop:
- Action starts at UTG (correct)
- But with heads-up tables, action should start at button, not UTG

**Why it happens:**
- Position logic isn't generalized to n-players; hardcoded for 2-player (button = small blind)
- Action availability isn't recalculated after folds
- No validation: is this player even allowed to act right now?

**Consequences:**
- Game becomes unplayable with full tables
- Players can act out of turn, giving them unfair information advantage
- Hand results may be invalid (someone was never offered action, hand is mistachiable)

**Prevention:**
- **Abstract position concept:** Define position relative to active players (dealer, SB, BB, UTG, etc.), not absolute seat
- **Action iterator:** Maintain current_actor pointer. After fold, advance to next active player in position order
- **Validation:** Before accepting action, verify `table.can_act(player_id, action_type)`
- **Comprehensive position tests:**
  - 2-player (button acts first preflop)
  - 3-10 player (UTG acts first preflop, SB acts first postflop)
  - All players folded except one
  - All players all-in (no more action)

**Detection:**
- Logs show "acted out of turn" or "acted twice in round"
- Unit tests for each table size (2-10)
- Integration test: play full hand with 9 players, verify action order

**Phase to catch:**
- **Phase 1 (Engine):** Generalize action order; test with 2, 4, 6, 9 player variants
- **Phase 2 (Multiplayer):** Verify with live tables

---

### Pitfall 9: Variant-Specific Rules Not Enforced (PLO vs NLH)

**What goes wrong:**
In PLO (Pot Limit Omaha), a player bets pot-sized amount, but server allows double that (no-limit bet):
- PLO: Max raise = pot size (exact calculation: 3x BB if pot is 2x BB)
- Game engine doesn't validate bet_amount against max_bet

Or hand construction:
- In PLO, player must use exactly 2 hole cards + 3 community cards (not any 5 from 6)
- In NLH, player can use any combination (1 hole + 4 community, or 2 hole + 3 community)
- At showdown, engine doesn't enforce this; hand is evaluated incorrectly

**Why it happens:**
- Engine is hardcoded for single variant; adding variant parameter but not enforcing variant-specific rules
- Validator doesn't check hand construction rules
- Bet size validator doesn't know current variant

**Consequences:**
- Game is unfair (all-in amounts are wrong)
- Hand results are invalid (hands that should be illegal are accepted)
- Agent training learns wrong strategy (if trained on game where pot-limit isn't enforced, agent assumes no-limit)

**Prevention:**
- **Variant registry:** Define each variant's rules in data structure:
  ```
  Variant {
    hole_cards: 2,
    hand_construction: "exactly_2_and_3",
    bet_limit: "pot_limit" | "no_limit",
    max_bet_fn: (pot, bb) => bet_calculation
  }
  ```
- **Validate at action time:** Before accepting bet, check `game.variant.validate_bet(amount, pot, bb)`
- **Validate at showdown:** Before accepting hand, check `game.variant.validate_hand_construction(hole_cards, board_cards)`
- **Test matrix per variant:** Each variant has separate test suite covering:
  - Min/max bets at various pot sizes
  - Hand construction edge cases (board = 5 cards, player has 2; player can't use 1 hole + 4 board in PLO)

**Detection:**
- Bet size violation: "Player bet $1000 but max is $600 in pot-limit"
- Hand construction violation: "Player used 1 hole + 4 board in PLO (invalid)"
- Unit tests fail for variant-specific rules

**Phase to catch:**
- **Phase 1 (Engine):** Enforce rules per variant before any game is played
- **Phase 2 (Multiplayer):** Verify with multiple variants simultaneously

---

### Pitfall 10: AI Agent Latency Causes Timeout Cascade

**What goes wrong:**
AI agent takes 8 seconds to decide, but player timeout is 30 seconds:
- First decision: agent takes 8s, player times out at 30s: OK
- Fourth decision in hand: agent takes 8s per decision × 4 = 32 seconds total: Player times out
- Hand is force-folded; agent never gets to see opponent's decision; training is interrupted

Or:
- 9-player game: each agent decision takes 2 seconds. Total hand time: 18+ seconds per decision round. Game grinds to halt
- Players rage-quit

**Why it happens:**
- Agent API is synchronous (server waits for decision)
- No timeout wrapping the agent call; agent can hang indefinitely
- Server architecture assumes instant decisions (human speed)

**Consequences:**
- Games become unplayably slow
- AI training is broken (hands are incomplete; agent never learns)
- Unplayable with full tables (N × agent latency = table speed)

**Prevention:**
- **Timeout wrapping agent call:** Set hard timeout on agent decision, e.g., 3 seconds
  ```python
  decision = timeout(agent.decide(state), timeout_sec=3)
  if decision is None:
      decision = DEFAULT_ACTION  # fold or check
  ```
- **Async agent calls:** Don't block entire table on agent decision
  - If agent is slow, other tables continue while waiting
  - Use thread pool or async I/O to avoid blocking
- **Agent latency budget:** During design, decide max latency per agent (e.g., 2 sec). Test agents for compliance
- **Offline agent training:** Never run expensive agent training during live play; batch it in background
- **Test with realistic agent latency:** Simulation includes 2-3 second delays to catch slowness early

**Detection:**
- Logs show "hand took 5 minutes" (should be <2)
- Agent decision log shows latencies > acceptable threshold
- Manual test: play 9-player hand with current agents, measure total time

**Phase to catch:**
- **Phase 4 (AI Integration):** Define and enforce agent latency budget before first live game with agents
- **Phase 3 (Testing):** Load test with target number of agents

---

### Pitfall 11: Non-Deterministic Agent Behavior Breaks Reproducibility

**What goes wrong:**
Same hand state, same agent, two different decisions:
- Hand A: Agent sees JJ, decides to raise
- Hand B: Agent sees JJ, decides to fold (due to random neural network dropout, or unstable floating point)

Results:
- Hand replays don't match original (agent takes different action)
- Training is inefficient (same state produces different labels; agent can't learn consistent policy)
- Debugging is impossible (can't reproduce the bug)

**Why it happens:**
- Agent uses `random.random()` or neural network with dropout (non-deterministic)
- Floating-point math is subtly different on different CPUs (x87 vs SSE vs GPU)
- Agent version changed; old decision doesn't match new agent's behavior

**Consequences:**
- Hand replays are useless (not reproducible)
- Agent training is unstable (label noise)
- Can't verify fairness post-hoc

**Prevention:**
- **Freeze random seed for production:** Agent initialization uses fixed seed, or RNG is seeded from `secrets` at table start
  - For training, use randomness; for live play, lock it down
- **Log agent version:** Every decision includes agent version/commit hash, so replays use exact same code
- **Floating-point determinism:** Use deterministic libraries (e.g., fixed-point arithmetic, or CPU pinning if needed)
- **Agent state validation:** Log agent internal state (weights, dropout mask) so you can verify replay used same state
- **Integration test:** Replay the same hand twice with same agent, verify decisions match byte-for-byte

**Detection:**
- Replay mismatch: "Agent log says action=raise, but replay produces action=fold"
- Training instability: Loss doesn't decrease (label noise)
- Agent version mismatch in logs

**Phase to catch:**
- **Phase 4 (AI Integration):** Enforce determinism from first agent integration
- **Phase 3 (Testing):** Replay every hand at least twice, verify determinism

---

## Minor Pitfalls

Mistakes that are annoying, but don't break the game.

### Pitfall 12: Missing or Incorrect Blind Posting

**What goes wrong:**
Player sits down at table, but blinds aren't posted correctly:
- Player seated at SB but doesn't pay SB yet (dealer hadn't moved to them)
- Player bought in for $500 but only $400 is on table
- Blind amounts change mid-hand (blind structure update but game in progress)

**Why it happens:**
- Buy-in and blind posting are separate steps; one is forgotten
- Blind update doesn't check if hand is in progress

**Prevention:**
- Validate at hand start: `assert sum(player.table_stake for each player) >= total_blinds`
- Blind posting is part of hand initialization: hand can't start until blinds are posted
- Blind structure updates only take effect between hands, not mid-hand

**Phase to catch:** Phase 2 (Multiplayer Core)

---

### Pitfall 13: Pot Display Rounding Errors

**What goes wrong:**
Display shows $99.99, but pot is actually $100.00. Visual inconsistency, doesn't affect gameplay

**Why it happens:**
- Floating-point division: pot / num_players has rounding
- Display doesn't match internal state

**Prevention:**
- Store all amounts as integers (cents, not dollars)
- Display integer directly (no floating-point conversion)

**Phase to catch:** Phase 2 (Multiplayer Core)

---

### Pitfall 14: Button Movement Logic Fails When Players Leave

**What goes wrong:**
Player at button sits out mid-hand. Button doesn't advance correctly next hand:
- Button was at seat 5, seat 5 leaves, button should move to seat 6
- But button stays at seat 5 (now empty)

**Why it happens:**
- Button movement doesn't account for dynamic seating

**Prevention:**
- After each hand, validate button position is occupied; advance if needed
- Test with player leave/join during live session

**Phase to catch:** Phase 2 (Multiplayer Core)

---

## Phase-Specific Warnings

| Phase | Topic | Likely Pitfall | Mitigation |
|-------|-------|---------------|-----------|
| Phase 1 (Engine) | Side pot logic | Off-by-one in pot layer calculation | Exhaustive test matrix (all stack combinations) |
| Phase 1 (Engine) | Card dealing | Weak RNG | Use `secrets`, add commitment protocol |
| Phase 1 (Engine) | Action order | Hardcoded for 2-player | Generalize to n-player from day one |
| Phase 2 (Multiplayer) | Concurrency | Race conditions in simultaneous actions | Implement action queue serialization first |
| Phase 2 (Multiplayer) | Network | Out-of-order messages | Add sequence numbers to all actions |
| Phase 2 (Multiplayer) | Timeouts | Game freezes on disconnect | Timeout escalation logic before live play |
| Phase 2 (Multiplayer) | State sync | Client/server divergence | Full state sync every 30s, divergence detection |
| Phase 3 (Testing) | Determinism | Non-reproducible hand replays | Enforce seed locking, log agent versions |
| Phase 3 (Testing) | Logging | Incomplete hand histories | Append-only log, replay verification |
| Phase 4 (AI) | Agent latency | Timeout cascade | Hard timeout on agent decisions |
| Phase 4 (AI) | Agent behavior | Non-deterministic decisions | Freeze RNG, log agent state |

---

## Research Gaps & Validation Needed

The following areas should be revisited during phase-specific research:

1. **Exact timeout thresholds:** Current research suggests 30-60 second timeouts are reasonable, but optimal values for n-player (9-max) need empirical validation during Phase 2 load testing

2. **Side pot edge cases:** The research covered basic multi-way all-ins, but edge cases like "all players all-in" or "min-raise with all-in" need exhaustive testing in Phase 1

3. **Agent latency budget:** What is realistic for live play? 1 second? 3 seconds? Depends on target audience (casual vs competitive). Needs Phase 4 definition

4. **RNG commitment protocol:** Provably fair dealing is crucial for credibility. The basic hash-commitment approach is known, but implementation details (seed format, verification UX) need Phase 2 design

5. **Hand history schema:** Exact fields needed for agent training (state vectors, decision context) should be designed during Phase 4 AI integration

---

## Sources

- [A Complete Guide to Poker Tournament Software Development](https://creatiosoft.com/blogs/complete-guide-poker-tournament-software-development/)
- [Online Poker Tournament Software in 2025: Trends, Features & Development Guide](https://www.brsoftech.com/blog/online-poker-tournament-software-development/)
- [WPT Global and Sweepstakes Poker Sites Impacted by Major Cloudflare Outage](https://pokerfuse.com/latest-news/2025/11/wpt-global-and-sweepstakes-poker-sites-impacted/)
- [Poker Game Development Guide 2024: Strategies & Tips](https://ilogos.biz/winning-strategies-in-poker-game-development-a-comprehensive-guide-for-2024/)
- [Real-Time Implementation: WebSocket and the Poker Engine](https://www.gamingcouchpotato.co.uk/2026/01/real-time-implementation-websocket-and.html)
- [All the Rules for Poker All-Ins](https://www.pokerlistings.com/poker-tools/poker-side-pot-calculator)
- [Side Pot Poker: Master All-in Scenarios & Pot Division](https://somuchpoker.com/poker-term/rules-side-pot-poker-strategy-guide)
- [Side Pots in Poker: What They Are and How To Calculate Them](https://www.borgataonline.com/en/blog/what-are-side-pots-poker-how-to-calculate/)
- [Multiplayer Game State Synchronization Optimization](https://www.zigpoll.com/content/how-can-we-optimize-realtime-server-synchronization-to-reduce-latency-in-high-concurrent-multiplayer-sessions-on-our-cloud-platform)
- [How does Multiplayer Game sync their state? Part-1](https://gist.github.com/qingwei91/535fa1f6b73062a46d716b741637aa8d)
- [Game Mechanics #1: Multiplayer Network Synchronization](https://canbayar91.medium.com/game-mechanics-1-multiplayer-network-synchronization-46cbe21be16a)
- [WebSockets in realtime gaming: Achieving low latency gameplay](https://pusher.com/blog/websockets-realtime-gaming-low-latency/)
- [A Survey and Taxonomy of Latency Compensation Techniques for Network Computer Games](https://dl.acm.org/doi/10.1145/3519023)
- [The AI Poker Battle of the LLMs: A detailed analysis](https://www.poker.org/poker-strategy/the-ai-poker-battle-of-the-llms-a-detailed-analysis-as5Bg7J3P4g2/)
- [ChatGPT is shockingly bad at poker - by Nate Silver](https://www.natesilver.net/p/chatgpt-is-shockingly-bad-at-poker)
- [Using On-Device AI with Unity and Sentis for Texas Hold'em](https://www.nomtek.com/blog/on-device-ai-for-texas-holdem)
- [Stackin' chips or losin' flips: LLMs and their Poker picks](https://medium.com/@AIFlyGuy/stackin-chips-or-losin-flips-llms-and-their-poker-picks-41e3e7e67483)
- [RLCard: Building Your Own Poker AI in 3 Steps](https://towardsdatascience.com/rlcard-building-your-own-poker-ai-in-3-steps-398aa864a0db/)
- [Provably Fair System and Transparent Casino Gameplay](https://www.pokerology.com/casinos/provably-fair/)
- [Poker Shuffling: Techniques, Randomness & Game Integrity](https://somuchpoker.com/poker-term/poker-shuffling-game-integrity)
- [Understanding Provable Fairness in Online Card Games](https://www.troymessenger.com/sponsored-content/understanding-provable-fairness-in-online-card-games-1e8fac28)
- [The Role of Random Number Generators in Fair Online Poker Gameplay](https://www.ibtimes.co.uk/role-random-number-generators-fair-online-poker-gameplay-1738209)
- [Online Poker Integrity and Fairness: Is Poker Rigged? (2026)](https://beastsofpoker.com/online-poker-rigged/)
- [How to Develop a Poker Hand History Tracker and Analyzer](https://pokergamedevelopers.com/how-to-develop-a-poker-hand-history-tracker-and-analyzer/)
- [Poker Hand History File Format Specification](https://arxiv.org/html/2312.11753v2)
- [Recording and Describing Poker Hands](https://arxiv.org/html/2312.11753v3)
- [6 Key Differences Between Pot Limit Omaha and No Limit Hold'Em](https://www.pokertraining.com/poker/blog/6-key-differences-plo-holdem/)
- [Pot Limit Omaha Rules – Master the Basics of PLO](https://pokercoaching.com/blog/how-to-play-poker/plo-poker-rules/)
- [Region based poker variant strategy](https://riditech.com/region-based-poker-variant-strategy-why-some-markets-prefer-plo-others-nlh/)
- [Differences Between PLO and NLHE](https://www.bsbpoker.com/differences-between-plo-and-nlhe)
- [How To Play Omaha Poker (PLO): Official Rules of the Game](https://pokernews.com/poker-rules/omaha-poker.htm)
- [Build a Multiplayer Game Server with WebSocket](https://tillitsdone.com/blogs/multiplayer-game-server-in-go/)
- [Building a multiplayer game using WebSockets - Part 1](https://dev.to/sauravmh/building-a-multiplayer-game-using-websockets-1n63)
- [How to Make a Game Multiplayer: Step-by-Step](https://www.seeles.ai/resources/blogs/how-to-make-a-game-multiplayer)
- [Race Conditions in State Machines](https://learn.snyk.io/lesson/race-condition/)
- [Simultaneous Turns in Game Design](https://kvachev.com/blog/posts/simultaneous-turns/)
- [Why Wait? Turning Sequential Turns Into Simultaneous Actions](https://makeitbigingames.com/2024/09/why-wait-turning-sequential-turns-into-simultaneous-turns/)
- [Blinds, Antes & The Button | Poker Rules](https://upswingpoker.com/poker-rules/blinds-antes-button/)
- [Rules for Button and Blind Use in Poker](https://www.pokerlistings.com/poker-guides/button-and-blind-use)
- [Poker Buttons and Blinds Explained](https://www.cardplayer.com/rules-of-poker/buttons-and-blinds)
- [Who Goes First in Poker and How Does Position Shape Action?](https://www.pokertube.com/article/who-goes-first-in-poker)
