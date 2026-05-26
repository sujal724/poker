#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Street {
    Preflop,
    Flop,
    Turn,
    River,
    Showdown,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum PlayerStatus {
    Waiting,
    Active,
    Folded,
    AllIn,
    Out,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ActionChoice {
    Fold,
    Check,
    Call,
    Bet(u32),
    Raise(u32),
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum BettingLimit {
    NoLimit,
    PotLimit,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PlayerState {
    pub seat: usize,
    pub stack: u32,
    pub commitment: u32,
    pub status: PlayerStatus,
    pub hole_cards: Vec<String>,
    pub last_action: Option<ActionChoice>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct TableConfig {
    pub variant: String,
    pub seat_count: usize,
    pub small_blind: u32,
    pub big_blind: u32,
    pub ante: u32,
    pub betting_limit: BettingLimit,
    pub starting_stack: u32,
    pub abstraction: String,
}

impl TableConfig {
    pub fn hunl() -> Self {
        Self {
            variant: "hunl".to_string(),
            seat_count: 2,
            small_blind: 50,
            big_blind: 100,
            ante: 10,
            betting_limit: BettingLimit::NoLimit,
            starting_stack: 20_000,
            abstraction: "paper_default".to_string(),
        }
    }
}
