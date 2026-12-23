use std::io::{self, BufRead, Write};
use std::thread;

use logsieve::{generated::levels::LEVELS, parser};

const CHUNK: usize = 4096;

fn value(args: &[String], flag: &str) -> Option<String> {
    let at = args.iter().position(|arg| arg == flag)?;
    args.get(at + 1).cloned()
}

/// Filters one chunk with several threads and writes it in input order.
fn flush(lines: &[String], minimum: usize, jobs: usize, out: &mut impl Write) -> io::Result<()> {
    let size = lines.len().div_ceil(jobs).max(1);
    let kept: Vec<Vec<&String>> = thread::scope(|scope| {
        let workers: Vec<_> = lines
            .chunks(size)
            .map(|part| {
                scope.spawn(move || {
                    part.iter().filter(|line| parser::keep(line, minimum)).collect()
                })
            })
            .collect();
        workers.into_iter().map(|worker| worker.join().unwrap()).collect()
    });
    for line in kept.into_iter().flatten() {
        writeln!(out, "{line}")?;
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let args: Vec<String> = std::env::args().collect();
    let wanted = value(&args, "--level").unwrap_or_else(|| "info".into());
    let minimum = LEVELS.iter().position(|name| *name == wanted).unwrap_or(0);
    let jobs = value(&args, "--jobs").and_then(|n| n.parse().ok()).unwrap_or(1).max(1);

    let mut out = io::stdout().lock();
    let mut chunk = Vec::with_capacity(CHUNK);
    for line in io::stdin().lock().lines() {
        chunk.push(line?);
        if chunk.len() == CHUNK {
            flush(&chunk, minimum, jobs, &mut out)?;
            chunk.clear();
        }
    }
    flush(&chunk, minimum, jobs, &mut out)
}
