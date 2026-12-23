use crate::generated::levels::LEVELS;

/// Position of the line's level in `LEVELS`, or `None` for a damaged line.
pub fn level(line: &str) -> Option<usize> {
    let word = line.split_whitespace().nth(1)?;
    LEVELS.iter().position(|name| name.eq_ignore_ascii_case(word))
}

/// Keeps lines at or above `minimum`. Damaged lines are kept.
pub fn keep(line: &str, minimum: usize) -> bool {
    level(line).is_none_or(|found| found >= minimum)
}
