use poker_abstractions::ActionAbstraction;
use poker_core::TableConfig;
use poker_engine::Table;

fn main() {
    let mut table = Table::new(TableConfig::hunl(), ActionAbstraction::paper_default());
    table.join_seat(0).expect("seat 0 should be available");
    table.join_seat(1).expect("seat 1 should be available");
    table.start_hand().expect("two seated players should allow a hand");

    if let Some(request) = table.current_request() {
        println!(
            "hand={} actor={} street={:?} pot={} legal_actions={:?}",
            table.hand_id, request.actor, request.street, request.pot_size, request.legal_actions
        );
    }
}
