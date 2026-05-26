use poker_core::{ActionChoice, Street};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ActionAbstraction {
    pub id: String,
    pub by_street: Vec<(Street, Vec<ActionChoice>)>,
}

impl ActionAbstraction {
    pub fn paper_default() -> Self {
        Self {
            id: "paper_default".to_string(),
            by_street: vec![
                (
                    Street::Preflop,
                    vec![
                        ActionChoice::Fold,
                        ActionChoice::Call,
                        ActionChoice::Raise(200),
                        ActionChoice::Raise(500),
                    ],
                ),
                (
                    Street::Flop,
                    vec![
                        ActionChoice::Check,
                        ActionChoice::Bet(250),
                        ActionChoice::Bet(500),
                        ActionChoice::Bet(1_000),
                    ],
                ),
                (
                    Street::Turn,
                    vec![
                        ActionChoice::Check,
                        ActionChoice::Bet(500),
                        ActionChoice::Bet(1_000),
                        ActionChoice::Bet(2_000),
                    ],
                ),
                (
                    Street::River,
                    vec![
                        ActionChoice::Check,
                        ActionChoice::Bet(500),
                        ActionChoice::Bet(1_500),
                        ActionChoice::Bet(3_000),
                    ],
                ),
            ],
        }
    }
}

