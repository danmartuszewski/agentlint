use std::hint::black_box;
use std::time::Instant;

fn main() {
    let start = Instant::now();
    for _ in 0..50_000_000u64 {
        black_box(logsieve::parser::level(black_box("12:00:01 WARN slow query")));
    }
    println!("level: {:?}", start.elapsed());
}
