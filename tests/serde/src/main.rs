//! Reads and writes JSON by serde_json, with the protocol of cli/src/main.rs. It knows operation 0 only.

use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();

    let mut output = Vec::new();
    let mut left = input.as_slice();
    while let [operation, a, b, c, d, rest @ ..] = left {
        assert_eq!(*operation, 0);
        let (data, rest) = rest.split_at(u32::from_le_bytes([*a, *b, *c, *d]) as usize);
        match serde_json::from_slice::<serde_json::Value>(data) {
            Ok(value) => {
                let text = serde_json::to_vec(&value).unwrap();
                output.push(1);
                output.extend_from_slice(&(text.len() as u32).to_le_bytes());
                output.extend_from_slice(&text);
            }
            Err(_) => output.push(0),
        }
        left = rest;
    }
    io::stdout().write_all(&output).unwrap();
}
