use logsieve::parser::{keep, level};

#[test]
fn damaged_lines_are_kept() {
    assert_eq!(level(""), None);
    assert!(keep("\u{0}garbage", 4));
}

#[test]
fn lower_levels_are_dropped() {
    assert!(!keep("12:00:01 DEBUG cache miss", 3));
    assert!(keep("12:00:01 ERROR disk full", 3));
}
