use poker_abstractions::ActionAbstraction;
use poker_core::{ActionChoice, BettingLimit, TableConfig};
use poker_engine::Table;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList};

fn action_name(action: &ActionChoice) -> String {
    match action {
        ActionChoice::Fold => "fold".to_string(),
        ActionChoice::Check => "check".to_string(),
        ActionChoice::Call => "call".to_string(),
        ActionChoice::Bet(amount) => format!("bet_{amount}"),
        ActionChoice::Raise(amount) => format!("raise_{amount}"),
    }
}

fn parse_action(name: &str) -> Option<ActionChoice> {
    match name {
        "fold" => Some(ActionChoice::Fold),
        "check" => Some(ActionChoice::Check),
        "call" => Some(ActionChoice::Call),
        _ if name.starts_with("bet_") => name
            .trim_start_matches("bet_")
            .parse::<u32>()
            .ok()
            .map(ActionChoice::Bet),
        _ if name.starts_with("raise_") => name
            .trim_start_matches("raise_")
            .parse::<u32>()
            .ok()
            .map(ActionChoice::Raise),
        _ => None,
    }
}

fn street_name(street: &poker_core::Street) -> &'static str {
    match street {
        poker_core::Street::Preflop => "preflop",
        poker_core::Street::Flop => "flop",
        poker_core::Street::Turn => "turn",
        poker_core::Street::River => "river",
        poker_core::Street::Showdown => "showdown",
    }
}

fn limit_name(limit: &BettingLimit) -> &'static str {
    match limit {
        BettingLimit::NoLimit => "no_limit",
        BettingLimit::PotLimit => "pot_limit",
    }
}

#[pyclass]
struct BoundTable {
    inner: Table,
}

#[pymethods]
impl BoundTable {
    #[staticmethod]
    fn hunl() -> Self {
        Self {
            inner: Table::new(TableConfig::hunl(), ActionAbstraction::paper_default()),
        }
    }

    #[staticmethod]
    #[pyo3(signature = (seat_count, ante=None))]
    fn no_limit(seat_count: usize, ante: Option<u32>) -> PyResult<Self> {
        if !(2..=9).contains(&seat_count) {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "seat_count must be between 2 and 9",
            ));
        }

        let mut config = TableConfig::hunl();
        config.variant = "nlhe".to_string();
        config.seat_count = seat_count;
        config.ante = ante.unwrap_or(10);
        config.betting_limit = BettingLimit::NoLimit;
        Ok(Self {
            inner: Table::new(config, ActionAbstraction::paper_default()),
        })
    }

    #[staticmethod]
    #[pyo3(signature = (seat_count, ante=None))]
    fn pot_limit(seat_count: usize, ante: Option<u32>) -> PyResult<Self> {
        if !(2..=9).contains(&seat_count) {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "seat_count must be between 2 and 9",
            ));
        }

        let mut config = TableConfig::hunl();
        config.variant = "plhe".to_string();
        config.seat_count = seat_count;
        config.ante = ante.unwrap_or(10);
        config.betting_limit = BettingLimit::PotLimit;
        Ok(Self {
            inner: Table::new(config, ActionAbstraction::paper_default()),
        })
    }

    fn join_seat(&mut self, seat: usize) -> PyResult<()> {
        self.inner
            .join_seat(seat)
            .map_err(|err| pyo3::exceptions::PyValueError::new_err(err))
    }

    fn start_hand(&mut self) -> PyResult<()> {
        self.inner
            .start_hand()
            .map_err(|err| pyo3::exceptions::PyValueError::new_err(err))
    }

    fn public_state(&self, py: Python<'_>) -> PyResult<PyObject> {
        let snapshot = self.inner.public_state();
        let payload = PyDict::new_bound(py);
        payload.set_item("hand_id", snapshot.hand_id)?;
        payload.set_item("street", street_name(&snapshot.street))?;
        payload.set_item("pot_size", snapshot.pot_size)?;
        payload.set_item("seat_count", snapshot.config.seat_count)?;
        payload.set_item("ante", snapshot.config.ante)?;
        payload.set_item("betting_limit", limit_name(&snapshot.config.betting_limit))?;
        payload.set_item("board_cards", snapshot.board_cards)?;

        let players = PyList::empty_bound(py);
        for player in snapshot.players {
            let player_dict = PyDict::new_bound(py);
            player_dict.set_item("seat", player.seat)?;
            player_dict.set_item("stack", player.stack)?;
            player_dict.set_item("commitment", player.commitment)?;
            player_dict.set_item("hole_cards", player.hole_cards)?;
            players.append(player_dict)?;
        }
        payload.set_item("players", players)?;
        Ok(payload.into_py(py))
    }

    fn export_decision_snapshot(&self, py: Python<'_>, actor_seat: usize) -> PyResult<PyObject> {
        let snapshot = self
            .inner
            .export_decision_snapshot(actor_seat)
            .map_err(|err| pyo3::exceptions::PyValueError::new_err(err))?;
        decision_snapshot_to_py(py, snapshot)
    }

    fn current_request(&self, py: Python<'_>) -> PyResult<PyObject> {
        let request = self
            .inner
            .current_request()
            .ok_or_else(|| pyo3::exceptions::PyValueError::new_err("no current request"))?;
        let payload = PyDict::new_bound(py);
        payload.set_item("actor", request.actor)?;
        payload.set_item("street", street_name(&request.street))?;
        payload.set_item("pot_size", request.pot_size)?;
        payload.set_item("to_call", request.to_call)?;
        payload.set_item("min_raise", request.min_raise)?;
        payload.set_item("max_raise", request.max_raise)?;

        let legal_actions = PyList::empty_bound(py);
        for action in request.legal_actions {
            legal_actions.append(action_name(&action))?;
        }
        payload.set_item("legal_actions", legal_actions)?;
        Ok(payload.into_py(py))
    }

    fn apply_action(&mut self, action: &str) -> PyResult<()> {
        let parsed = parse_action(action).ok_or_else(|| {
            pyo3::exceptions::PyValueError::new_err("action string is not recognized")
        })?;
        if let Some(request) = self.inner.current_request() {
            match parsed {
                ActionChoice::Raise(amount) | ActionChoice::Bet(amount) => {
                    if amount < request.min_raise {
                        return Err(pyo3::exceptions::PyValueError::new_err(
                            "raise amount is below the minimum raise",
                        ));
                    }
                    if amount > request.max_raise {
                        return Err(pyo3::exceptions::PyValueError::new_err(
                            "raise amount exceeds the table limit",
                        ));
                    }
                }
                _ => {}
            }
        }
        self.inner.apply_action(parsed);
        Ok(())
    }
}

fn decision_snapshot_to_py(py: Python<'_>, snapshot: poker_api::DecisionSnapshot) -> PyResult<PyObject> {
    let payload = PyDict::new_bound(py);
    payload.set_item("street", street_name(&snapshot.street))?;
    payload.set_item("pot_size", snapshot.pot_size)?;
    payload.set_item("to_call", snapshot.to_call)?;
    payload.set_item("hero_stack", snapshot.hero_stack)?;
    payload.set_item("villain_stack", snapshot.villain_stack)?;
    payload.set_item("hero_cards", snapshot.hero_cards)?;
    payload.set_item("board_cards", snapshot.board_cards)?;
    payload.set_item("actions_this_street", snapshot.actions_this_street)?;

    let legal_actions = PyList::empty_bound(py);
    for action in snapshot.legal_actions {
        legal_actions.append(action_name(&action))?;
    }
    payload.set_item("legal_actions", legal_actions)?;
    payload.set_item("label", snapshot.label.as_ref().map(action_name))?;

    Ok(payload.into_py(py))
}

#[pyfunction]
fn sample_hunl_snapshot(py: Python<'_>) -> PyResult<PyObject> {
    let mut table = Table::new(TableConfig::hunl(), ActionAbstraction::paper_default());
    table
        .join_seat(0)
        .map_err(|err| pyo3::exceptions::PyValueError::new_err(err))?;
    table
        .join_seat(1)
        .map_err(|err| pyo3::exceptions::PyValueError::new_err(err))?;
    table
        .start_hand()
        .map_err(|err| pyo3::exceptions::PyValueError::new_err(err))?;

    let snapshot = table
        .export_decision_snapshot(0)
        .map_err(|err| pyo3::exceptions::PyValueError::new_err(err))?;
    decision_snapshot_to_py(py, snapshot)
}

#[pymodule]
fn poker_py(_py: Python<'_>, module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_class::<BoundTable>()?;
    module.add_function(wrap_pyfunction!(sample_hunl_snapshot, module)?)?;
    Ok(())
}
