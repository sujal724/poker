use std::collections::BTreeMap;

use poker_api::ActionRequest;
use poker_core::ActionChoice;

#[derive(Clone, Debug, Default)]
pub struct RegretTable {
    regrets: BTreeMap<String, f64>,
}

impl RegretTable {
    pub fn update(&mut self, infoset: &str, regret: f64) {
        let entry = self.regrets.entry(infoset.to_string()).or_insert(0.0);
        *entry = (*entry * 0.95) + regret;
    }

    pub fn get(&self, infoset: &str) -> f64 {
        *self.regrets.get(infoset).unwrap_or(&0.0)
    }
}

pub fn discounted_cfr_step(request: &ActionRequest, table: &mut RegretTable) -> ActionChoice {
    let fallback = request
        .legal_actions
        .first()
        .cloned()
        .unwrap_or(ActionChoice::Check);
    let infoset = format!("seat:{}:street:{:?}", request.actor, request.street);
    table.update(&infoset, 1.0);
    fallback
}

