//! Runs many cases in one process, for tests/differential.py.
//!
//! A case is an operation's byte, a length of four bytes, lowest first, and that many bytes.
//! An answer is 1, a length and the bytes, or just 0 for `None`.

use std::io::{self, Read, Write};

use coilson::{Number, read, write};

/// A value's bytes after 1, or 0 and eight zeros.
fn push(answer: &mut Vec<u8>, value: Option<[u8; 8]>) {
    answer.push(value.is_some() as u8);
    answer.extend_from_slice(&value.unwrap_or([0; 8]));
}

fn run(operation: u8, data: &[u8]) -> Option<Vec<u8>> {
    match operation {
        0 => Some(write(&read(data)?)),
        1 => {
            let number = Number::new(std::str::from_utf8(data).ok()?)?;
            let mut answer = Vec::new();
            push(&mut answer, number.as_i64().map(i64::to_le_bytes));
            push(&mut answer, number.as_u64().map(u64::to_le_bytes));
            push(&mut answer, number.as_f64().map(f64::to_le_bytes));
            Some(answer)
        }
        2 => {
            let value = f64::from_le_bytes(data.try_into().unwrap());
            Some(Number::from_f64(value)?.as_str().as_bytes().to_vec())
        }
        3 => Some(Number::from(i64::from_le_bytes(data.try_into().unwrap())).as_str().as_bytes().to_vec()),
        4 => Some(Number::from(u64::from_le_bytes(data.try_into().unwrap())).as_str().as_bytes().to_vec()),
        5 => {
            // The name's length in one byte, the name, and the tree.
            let (name, text) = data[1..].split_at(data[0] as usize);
            Some(write(read(text)?.get(std::str::from_utf8(name).ok()?)?))
        }
        _ => panic!("unknown operation"),
    }
}

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();

    let mut output: Vec<u8> = Vec::new();
    let mut at = 0;
    while at < input.len() {
        let size = [input[at + 1], input[at + 2], input[at + 3], input[at + 4]];
        let start = at + 5;
        let end = start + u32::from_le_bytes(size) as usize;
        match run(input[at], &input[start..end]) {
            Some(answer) => {
                output.push(1);
                output.extend_from_slice(&(answer.len() as u32).to_le_bytes());
                output.extend_from_slice(&answer);
            }
            None => output.push(0),
        }
        at = end;
    }
    io::stdout().write_all(&output).unwrap();
}
