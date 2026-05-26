use poker_abstractions::ActionAbstraction;
use poker_api::{ActionRequest, DecisionSnapshot, HandSnapshot, ReplayEvent};
use poker_core::{ActionChoice, BettingLimit, PlayerState, PlayerStatus, Street, TableConfig};

pub type EngineResult<T> = Result<T, &'static str>;

#[derive(Clone, Debug)]
pub struct Table {
    pub config: TableConfig,
    pub players: Vec<PlayerState>,
    pub hand_id: u64,
    pub dealer_button: usize,
    pub action_index: usize,
    pub actions_this_street: usize,
    pub street: Street,
    pub pot_size: u32,
    pub board_cards: Vec<String>,
    pub deck: Vec<String>,
    pub next_board_card_index: usize,
    pub events: Vec<ReplayEvent>,
    pub abstraction: ActionAbstraction,
}

impl Table {
    pub fn new(config: TableConfig, abstraction: ActionAbstraction) -> Self {
        Self {
            config,
            players: Vec::new(),
            hand_id: 0,
            dealer_button: 0,
            action_index: 0,
            actions_this_street: 0,
            street: Street::Preflop,
            pot_size: 0,
            board_cards: Vec::new(),
            deck: Vec::new(),
            next_board_card_index: 0,
            events: Vec::new(),
            abstraction,
        }
    }

    pub fn join_seat(&mut self, seat: usize) -> EngineResult<()> {
        if seat >= self.config.seat_count {
            return Err("seat is outside configured table bounds");
        }
        if self.players.iter().any(|player| player.seat == seat) {
            return Err("seat is already occupied");
        }
        self.players.push(PlayerState {
            seat,
            stack: self.config.starting_stack,
            commitment: 0,
            status: PlayerStatus::Waiting,
            hole_cards: Vec::new(),
            last_action: None,
        });
        Ok(())
    }

    pub fn start_hand(&mut self) -> EngineResult<()> {
        if self.players.len() < 2 {
            return Err("at least two players are required to start a hand");
        }
        self.deck = Self::deck(self.hand_id as usize);
        self.hand_id += 1;
        self.street = Street::Preflop;
        self.pot_size = self.config.small_blind
            + self.config.big_blind
            + (self.config.ante * self.players.len() as u32);
        self.action_index = 0;
        self.actions_this_street = 0;
        self.board_cards.clear();
        self.next_board_card_index = self.players.len() * 2;
        for (index, player) in self.players.iter_mut().enumerate() {
            player.commitment = 0;
            player.status = PlayerStatus::Active;
            player.hole_cards = vec![
                self.deck[index * 2].clone(),
                self.deck[(index * 2) + 1].clone(),
            ];
            player.last_action = None;
        }
        self.events.push(ReplayEvent {
            hand_id: self.hand_id,
            seat: self.dealer_button,
            street: self.street,
            description: "hand_started".to_string(),
        });
        Ok(())
    }

    fn deck(seed: usize) -> Vec<String> {
        let ranks = [
            "A", "K", "Q", "J", "T", "9", "8", "7", "6", "5", "4", "3", "2",
        ];
        let suits = ["s", "h", "d", "c"];
        let mut deck = Vec::with_capacity(52);
        for suit in suits {
            for rank in ranks {
                deck.push(match (rank, suit) {
                    ("T", _) => format!("T{suit}"),
                    _ => format!("{rank}{suit}"),
                });
            }
        }
        let rotation = seed % deck.len().max(1);
        deck.rotate_left(rotation);
        deck
    }

    fn advance_street(&mut self) {
        self.actions_this_street = 0;
        self.action_index = 0;
        match self.street {
            Street::Preflop => {
                self.street = Street::Flop;
                self.reveal_board_cards(3);
            }
            Street::Flop => {
                self.street = Street::Turn;
                self.reveal_board_cards(1);
            }
            Street::Turn => {
                self.street = Street::River;
                self.reveal_board_cards(1);
            }
            Street::River => {
                self.street = Street::Showdown;
            }
            Street::Showdown => {}
        }
    }

    fn reveal_board_cards(&mut self, count: usize) {
        for _ in 0..count {
            if let Some(card) = self.deck.get(self.next_board_card_index) {
                self.board_cards.push(card.clone());
                self.next_board_card_index += 1;
            }
        }
    }

    pub fn current_request(&self) -> Option<ActionRequest> {
        let actor = self.players.get(self.action_index)?;
        let max_raise = match self.config.betting_limit {
            BettingLimit::NoLimit => actor.stack,
            BettingLimit::PotLimit => self.pot_size + self.config.big_blind,
        };
        Some(ActionRequest {
            actor: actor.seat,
            street: self.street,
            pot_size: self.pot_size,
            to_call: self.config.big_blind,
            min_raise: self.config.big_blind,
            max_raise,
            legal_actions: self
                .abstraction
                .by_street
                .iter()
                .find(|(street, _)| *street == self.street)
                .map(|(_, actions)| actions.clone())
                .unwrap_or_else(|| vec![ActionChoice::Fold, ActionChoice::Check]),
        })
    }

    pub fn apply_action(&mut self, action: ActionChoice) {
        if let Some(player) = self.players.get_mut(self.action_index) {
            player.last_action = Some(action.clone());
            match action {
                ActionChoice::Fold => player.status = PlayerStatus::Folded,
                ActionChoice::Check => {}
                ActionChoice::Call => {
                    player.commitment += self.config.big_blind;
                    self.pot_size += self.config.big_blind;
                }
                ActionChoice::Bet(amount) | ActionChoice::Raise(amount) => {
                    player.commitment += amount;
                    self.pot_size += amount;
                }
            }
            self.events.push(ReplayEvent {
                hand_id: self.hand_id,
                seat: player.seat,
                street: self.street,
                description: format!("{:?}", player.last_action),
            });
            self.actions_this_street += 1;
            self.action_index = (self.action_index + 1) % self.players.len().max(1);
            if self.actions_this_street >= self.players.len() {
                self.advance_street();
            }
        }
    }

    pub fn public_state(&self) -> HandSnapshot {
        HandSnapshot {
            hand_id: self.hand_id,
            config: self.config.clone(),
            street: self.street,
            players: self.players.clone(),
            pot_size: self.pot_size,
            board_cards: self.board_cards.clone(),
        }
    }

    pub fn export_decision_snapshot(&self, actor_seat: usize) -> EngineResult<DecisionSnapshot> {
        let actor = self
            .players
            .iter()
            .find(|player| player.seat == actor_seat)
            .ok_or("actor seat is not occupied")?;
        let villain = self
            .players
            .iter()
            .find(|player| player.seat != actor_seat)
            .ok_or("a second player is required for HUNL exports")?;
        let request = self.current_request().ok_or("no current action request is available")?;

        Ok(DecisionSnapshot {
            street: self.street,
            pot_size: self.pot_size,
            to_call: request.to_call,
            hero_stack: actor.stack,
            villain_stack: villain.stack,
            hero_cards: actor.hole_cards.clone(),
            board_cards: self.board_cards.clone(),
            actions_this_street: self
                .events
                .iter()
                .filter(|event| event.street == self.street)
                .map(|event| event.description.clone())
                .collect(),
            legal_actions: request.legal_actions,
            label: actor.last_action.clone(),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::Table;
    use poker_abstractions::ActionAbstraction;
    use poker_core::{ActionChoice, BettingLimit, TableConfig};

    #[test]
    fn start_hand_requires_two_players() {
        let mut table = Table::new(TableConfig::hunl(), ActionAbstraction::paper_default());
        let error = table.start_hand().expect_err("hand start should fail");
        assert_eq!(error, "at least two players are required to start a hand");
    }

    #[test]
    fn join_seat_rejects_out_of_range_and_duplicate_seats() {
        let mut config = TableConfig::hunl();
        config.seat_count = 9;
        let mut table = Table::new(config, ActionAbstraction::paper_default());

        table.join_seat(0).expect("seat 0 should be free");
        let duplicate = table.join_seat(0).expect_err("duplicate seat should fail");
        let out_of_range = table.join_seat(9).expect_err("seat 9 should be invalid");

        assert_eq!(duplicate, "seat is already occupied");
        assert_eq!(out_of_range, "seat is outside configured table bounds");
    }

    #[test]
    fn action_application_updates_pot_and_public_snapshot() {
        let mut table = Table::new(TableConfig::hunl(), ActionAbstraction::paper_default());
        table.join_seat(0).expect("seat 0 should be free");
        table.join_seat(1).expect("seat 1 should be free");
        table.start_hand().expect("two players should be enough");

        table.apply_action(ActionChoice::Call);
        let snapshot = table.public_state();

        assert_eq!(snapshot.hand_id, 1);
        assert_eq!(snapshot.pot_size, 270);
        assert_eq!(snapshot.players.len(), 2);
        assert_eq!(snapshot.players[0].commitment, 100);
        assert_eq!(table.events.len(), 2);
    }

    #[test]
    fn export_decision_snapshot_reflects_current_actor_view() {
        let mut table = Table::new(TableConfig::hunl(), ActionAbstraction::paper_default());
        table.join_seat(0).expect("seat 0 should be free");
        table.join_seat(1).expect("seat 1 should be free");
        table.start_hand().expect("two players should be enough");

        let snapshot = table
            .export_decision_snapshot(0)
            .expect("actor snapshot should export");

        assert_eq!(snapshot.street, poker_core::Street::Preflop);
        assert_eq!(snapshot.pot_size, 170);
        assert_eq!(snapshot.to_call, 100);
        assert_eq!(snapshot.hero_cards, vec!["As".to_string(), "Ks".to_string()]);
        assert_eq!(snapshot.legal_actions.len(), 4);
        assert_eq!(snapshot.actions_this_street, vec!["hand_started".to_string()]);
        assert_eq!(snapshot.label, None);
    }

    #[test]
    fn pot_limit_request_caps_max_raise_to_pot_plus_call() {
        let mut config = TableConfig::hunl();
        config.betting_limit = BettingLimit::PotLimit;
        let mut table = Table::new(config, ActionAbstraction::paper_default());
        table.join_seat(0).expect("seat 0 should be free");
        table.join_seat(1).expect("seat 1 should be free");
        table.start_hand().expect("two players should be enough");

        let request = table.current_request().expect("request should exist");
        assert_eq!(request.max_raise, 270);
    }

    #[test]
    fn start_hand_deals_unique_hole_cards_to_each_player() {
        let mut config = TableConfig::hunl();
        config.seat_count = 3;
        let mut table = Table::new(config, ActionAbstraction::paper_default());
        table.join_seat(0).expect("seat 0 should be free");
        table.join_seat(1).expect("seat 1 should be free");
        table.join_seat(2).expect("seat 2 should be free");
        table.start_hand().expect("three players should still be dealt cards");

        assert_ne!(table.players[0].hole_cards, table.players[1].hole_cards);
        assert_ne!(table.players[1].hole_cards, table.players[2].hole_cards);
        assert_ne!(table.players[0].hole_cards, table.players[2].hole_cards);
    }

    #[test]
    fn preflop_round_advances_to_flop_after_all_players_act() {
        let mut table = Table::new(TableConfig::hunl(), ActionAbstraction::paper_default());
        table.join_seat(0).expect("seat 0 should be free");
        table.join_seat(1).expect("seat 1 should be free");
        table.start_hand().expect("two players should be enough");

        table.apply_action(ActionChoice::Call);
        table.apply_action(ActionChoice::Call);

        assert_eq!(table.street, poker_core::Street::Flop);
        assert_eq!(table.board_cards.len(), 3);
    }

    #[test]
    fn consecutive_hands_do_not_reuse_the_same_hole_cards() {
        let mut table = Table::new(TableConfig::hunl(), ActionAbstraction::paper_default());
        table.join_seat(0).expect("seat 0 should be free");
        table.join_seat(1).expect("seat 1 should be free");
        table.start_hand().expect("two players should be enough");
        let first_hand = table.players[0].hole_cards.clone();

        table.start_hand().expect("next hand should start");
        let second_hand = table.players[0].hole_cards.clone();

        assert_ne!(first_hand, second_hand);
    }
}
