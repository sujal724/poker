# Feature Landscape

**Domain:** Generalized n-player multiplayer poker platform with AI agent support
**Researched:** 2026-04-30
**Confidence:** HIGH (official platform documentation + industry standards + multiple sources)

## Table Stakes

Features users expect. Missing these = product feels incomplete to players and agents.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Core game flow** (seating, button movement, blinds, betting rounds) | Fundamental to any poker game; all platforms implement this | HIGH | Multi-way decisions, action ordering significantly harder than heads-up |
| **Hand showdown & pot distribution** | Players need to know who won and why | HIGH | All-in logic, side pots, split pots are notoriously complex; single implementation mistake breaks game integrity |
| **Real-time multiplayer** (2-10 player tables, simultaneous play) | Expected at industry standard; WebSocket-based communication for sub-second updates | MEDIUM | Requires low-latency architecture but standard technology |
| **Player seating & table management** | Expected for any multiplayer game | MEDIUM | Position tracking, seat assignment, table balancing in tournaments |
| **Session persistence & rejoin** | Players disconnect; they expect to return to same table without losing their seat | MEDIUM | Standard 30-second grace period to reconnect before auto-fold/check |
| **Texas Hold'em support** | Most popular variant; players expect this as minimum | MEDIUM | Already implemented in existing codebase; generalize to n-player |
| **Betting mechanics** (fold, check, call, raise, all-in, bet sizing) | Core to every poker game | HIGH | Side pot calculations when multiple players all-in simultaneously is major source of bugs |
| **Action validation** | Prevent illegal moves; enforce poker rules (e.g., min-raise, action order) | MEDIUM | Standard game logic; complexity increases with all-in scenarios |
| **Game state visibility** | Players see their cards, community cards, chip stacks, pot size, action history | LOW | UI challenge more than engineering challenge |
| **Hand history logging** | Players need records of hands played for analysis and dispute resolution | LOW | Store structured game events; reconstruct on demand |

## Differentiators

Features that set the platform apart. Competitive advantage or learning-specific value.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **AI agent integration** (standardized decision API) | Agents play alongside humans; transparency builds trust and learning opportunity | HIGH | Requires stable agent interface, rate limiting, timeout handling, fair action allocation |
| **Transparent decision reasoning** (show why agents act) | Agents explain their logic (GTO principles, EV calculations, range reasoning); unique for training | HIGH | Agents must export reasoning at decision time; requires custom agent policy output beyond move selection |
| **Hand replay & detailed analysis** | Step through hands, see odds at each street, compare to optimal (GTO) play | MEDIUM | Build on top of hand history; pair with GTO solver queries or pre-computed optimal ranges |
| **Training mode with optimal action hints** | Show recommended action or greyed-out mistakes during play; helps players learn | MEDIUM | Real-time GTO queries can be slow; need pre-computed solution sets or cached solver outputs |
| **Support multiple poker variants** (PLO, short-deck, mixed games) | Expands audience and research capabilities; rare differentiator | HIGH | Each variant has different hand rankings, betting rules, card distribution; game engine redesign required |
| **Tournament infrastructure** (MTT, blind progression, eliminations, payouts) | Multi-table tournaments are standard at scale; enables competitive play and engagement | HIGH | Requires table balancing, blind timer sync, real-time leaderboard updates, payout calculations |
| **Ranked leaderboards & statistics** | Players compete for standing; drives retention and engagement | MEDIUM | Depends on tournament or long-term cash tracking; UI + analytics backend |
| **Agent training/hosting platform** | Researchers train and deploy agents on platform; agents compete in managed games | VERY HIGH | Custom infrastructure: agent lifecycle management, resource allocation, versioning, deployment safety |
| **Configurable blind structures & stakes** | Support cash games at various levels; research-friendly configurability | LOW | Simple parameter configuration; complexity only if adding dynamic/blind-on-demand features |

## Anti-Features

Features to explicitly NOT build (or defer well past v1).

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| **Real-money wagering** | Regulatory nightmare; major compliance costs; not core to training value proposition | Use virtual chips/training currency; add real-money later if jurisdiction permits |
| **Native mobile apps (iOS/Android)** | Major development overhead (2+ platforms); web-responsive design covers 80% of use cases | Build responsive web UI; native apps only if player demand and budget allow (v2+) |
| **Video/voice chat & social features** | Out of scope for v1; adds complexity (WebRTC, moderation), distraction from game design | Focus on game quality first; add social layers after core gameplay solid |
| **Private/invite-only rooms** | Fragmented player pool; complicates matchmaking; not needed for MVP | Use public tables; add private rooms in v2 if customer request is strong |
| **Real-time assistance (RTA) tools during play** | Cheating mechanism; undermines fair play; explicitly banned at major platforms | Allow analysis *after* hand completes; training hints only in "Training Mode" with clear labeling |
| **Spectator/sweat mode (MVP)** | Adds real-time viewer infrastructure; complicates security (hand concealment); defer to v2 | Enable public hand replays post-game instead; full spectator in v2 |
| **Anonymous play without accounts** | No way to track agent performance, prevent collusion, or enforce bans | Require login; lightweight signup only (no KYC for non-monetary play) |

## Feature Dependencies

**Core game engine must be built first:**
- Seating & button movement → Action validation → Betting mechanics → Showdown & pot distribution
- All other features depend on stable core engine

**Multiplayer infrastructure enables:**
- Real-time multiplayer → Session persistence → Tournament infrastructure

**Agent integration enables:**
- Decision API → Transparent reasoning → Training mode hints

**Tournament infrastructure depends on:**
- Core multiplayer → Table management → Leaderboards

**Variant support requires:**
- Generalized game engine (not Texas Hold'em specific)
- Configurable hand rankings and card rules
- Existing seating, betting, showdown logic

**Visualization requires:**
- Hand history data + game state snapshots
- Rebuilt for each variant (different board sizes, hand rankings)

## MVP Recommendation

**Prioritize (Phase 1-2):**
1. **Core game flow (n-player Texas Hold'em)** — Generalize existing Rust engine to 2-10 players; robust all-in/side pot logic
2. **Real-time multiplayer** — WebSocket table server, state synchronization
3. **Player session management** — Login, table join/leave, reconnection
4. **Hand history & logging** — Record all decisions for replay and analysis
5. **Basic agent integration API** — Standardized interface for agents to receive state, return action

**Defer but sequence early (Phase 2-3):**
- Transparent decision reasoning (agents export rationale alongside moves)
- Training mode with optimal action hints
- Tournament infrastructure (multi-table management, blind progression)
- Hand replay tool (build on logged histories)

**Defer to v2:**
- PLO and short-deck variants (lock in n-player generalization first)
- Ranked leaderboards and statistics dashboard
- Agent training/hosting infrastructure (complex; do after core platform stable)
- Real-money support
- Native mobile apps
- Video chat or spectator mode

**Never build (unless major requirement change):**
- Real-time assistance during play (training mode is the safe alternative)
- Invite-only rooms (focus on public matchmaking)
- Anonymous play
- Blockchain/NFT elements

## Complexity Ranking (Hardest First)

1. **Agent training/hosting platform** (VERY HIGH) — Custom infrastructure for agent lifecycle, resource isolation, safe deployment
2. **All-in logic & side pot calculation** (HIGH) — Multiple edge cases; single bug breaks game integrity; takes weeks to get right even with reference implementations
3. **Poker variant support (PLO, short-deck)** (HIGH) — Requires complete hand ranking changes, board rules, all downstream logic must adapt
4. **Tournament infrastructure** (HIGH) — Table balancing, blind timers, eliminations, leaderboard sync, payout logic
5. **Transparent decision reasoning** (HIGH) — Agents must export reasoning; requires agent training pipeline to support this; non-trivial integration
6. **Real-time multiplayer synchronization** (MEDIUM) — WebSocket infrastructure standard; main challenge is concurrency and latency
7. **Session persistence & reconnection** (MEDIUM) — Straightforward with proper state management
8. **Hand replay & analysis tools** (MEDIUM) — Depends on hand history data; standard tech
9. **Training mode hints** (MEDIUM) — Needs GTO solver integration or cached solution sets
10. **Core game flow** (MEDIUM) — Foundational but achievable with careful design
11. **Basic seating & table management** (LOW) — Standard game server concepts

## Success Criteria by Feature

| Feature | "Done" Looks Like |
|---------|------------------|
| Core game flow | All poker rules enforced; 10 simultaneous games with no corruption |
| Real-time multiplayer | < 500ms latency on action-to-view; all players see consistent state |
| Session persistence | Player can rejoin within 30s grace period; no chips lost |
| Agent integration | Agents receive game state and return legal actions; latency < 100ms |
| Transparent reasoning | Agent decision paired with text/structured explanation of logic |
| Hand replay | Step through all streets; see EV/odds at each decision point |
| Training hints | Optimal action displays without spoiling outcome; clearly labeled as "suggested" |
| Tournament infrastructure | 32+ players across 4+ tables; blind progression automatic; leaderboard live |
| Hand history | 100% of game events logged; any hand reconstructed from logs |

## Sources

- [Top Features of Modern Poker Tournament Platforms in 2026](https://pokergamedevelopers.com/top-poker-tournament-platform-features-2026/)
- [10 Must-Have Features for Online Poker Platforms in 2026](https://pokergamedevelopers.com/must-have-features-online-poker-platform-2026/)
- [10 Features Every Online Poker Platform Needs to Succeed in 2026](https://innosoft-group.com/10-features-every-online-poker-platform-needs-to-succeed/)
- [Best Online Poker Software Providers in 2026](https://www.brsoftech.com/blog/best-online-poker-software-provider/)
- [Multiplayer Poker Game Development: Key Challenges and Proven Solutions](https://creatiosoft.com/blogs/developing-a-multiplayer-poker-game-challenges-and-solutions/)
- [Best AI Poker Tools (2026): How Smart Players Are Winning Differently](https://theaisurf.com/ai-poker-tools/)
- [GTO Wizard - The #1 App for Poker Players](https://gtowizard.com/)
- [How AI Tools Are Changing Poker Training](https://www.pokertube.com/article/how-ai-tools-are-changing-poker-training)
- [Poker Hand Replayer | Poker Copilot](https://pokercopilot.com/poker-hand-replayer)
- [Short Deck Poker: Game Rules, Variations, How To Play, Strategy & Tips](https://www.getmega.com/poker/learn/how-to-play-short-deck-poker/)
- [Building a Multi-Table Tournament (MTT) System for Your Poker Platform](https://pokergamedevelopers.com/build-multi-table-tournament-system-poker-platform/)
- [How to Build a Transaction Engine for Complex Pot and Side-Pot Management in Poker](https://bettoblock.com/build-poker-transaction-engine-pot-sidepot-management/)
- [How to Prevent Cheating in Online Poker](https://evenbetgaming.com/blog/articles/how-to-prevent-cheating-in-online-poker/)
- [Learn How to Rejoin CoinPoker Tournaments If Disconnected](https://coinpoker.com/help/how-to-rejoin-tournaments/)
- [Tournaments & Disconnection Protection | Bovada Help Center](https://www.bovada.lv/articles/poker-disconnection-protection)
