#![forbid(unsafe_code)]

//! CLI entrypoint for wbcsd-pact-worker (`--worker` persistent JSON-line stdio IPC).

use std::io::{self, BufRead, Write};
use wbcsd_pact_worker::process_worker_line;

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.iter().any(|a| a == "--version") {
        println!("wbcsd-pact-worker 1.0.0");
        return;
    }
    if args.iter().any(|a| a == "--selftest") {
        let resp = process_worker_line(r#"{"id":1,"method":"ping","params":{}}"#);
        println!("{resp}");
        return;
    }
    if !args.iter().any(|a| a == "--worker") {
        eprintln!("Usage: wbcsd-pact-worker [--worker | --selftest | --version]");
        std::process::exit(2);
    }

    let stdin = io::stdin();
    let stdout = io::stdout();
    let mut out = io::BufWriter::new(stdout.lock());

    for line_res in stdin.lock().lines() {
        match line_res {
            Ok(line) => {
                let trimmed = line.trim();
                if trimmed.is_empty() {
                    continue;
                }
                let resp = process_worker_line(trimmed);
                if writeln!(out, "{resp}").is_err() || out.flush().is_err() {
                    break;
                }
            }
            Err(_) => break,
        }
    }
}
