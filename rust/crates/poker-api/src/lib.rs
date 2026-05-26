use poker_core::{ActionChoice, PlayerState, Street, TableConfig};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ActionRequest {
    pub actor: usize,
    pub street: Street,
    pub pot_size: u32,
    pub to_call: u32,
    pub min_raise: u32,
    pub max_raise: u32,
    pub legal_actions: Vec<ActionChoice>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ReplayEvent {
    pub hand_id: u64,
    pub seat: usize,
    pub street: Street,
    pub description: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct HandSnapshot {
    pub hand_id: u64,
    pub config: TableConfig,
    pub street: Street,
    pub players: Vec<PlayerState>,
    pub pot_size: u32,
    pub board_cards: Vec<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct DecisionSnapshot {
    pub street: Street,
    pub pot_size: u32,
    pub to_call: u32,
    pub hero_stack: u32,
    pub villain_stack: u32,
    pub hero_cards: Vec<String>,
    pub board_cards: Vec<String>,
    pub actions_this_street: Vec<String>,
    pub legal_actions: Vec<ActionChoice>,
    pub label: Option<ActionChoice>,
}

pub trait PolicyProvider {
    fn policy_id(&self) -> &str;
    fn choose_action(&self, request: &ActionRequest) -> ActionChoice;
}
