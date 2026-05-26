use poker_core::TableConfig;

pub trait GameVariant {
    fn id(&self) -> &'static str;
    fn min_players(&self) -> usize;
    fn max_players(&self) -> usize;
    fn default_config(&self) -> TableConfig;
}

pub struct HeadsUpNoLimitTexasHoldem;

impl GameVariant for HeadsUpNoLimitTexasHoldem {
    fn id(&self) -> &'static str {
        "hunl"
    }

    fn min_players(&self) -> usize {
        2
    }

    fn max_players(&self) -> usize {
        2
    }

    fn default_config(&self) -> TableConfig {
        TableConfig::hunl()
    }
}

