---
title_vi: Ownership & Borrowing trong Rust — Hiểu sâu từ gốc
title_en: Ownership & Borrowing in Rust — A Deep Dive
date: 2026-03-27
tags: [rust]
excerpt_vi: Tìm hiểu cơ chế ownership, borrowing và lifetime — nền tảng giúp Rust đảm bảo memory safety mà không cần garbage collector...
excerpt_en: Understanding ownership, borrowing and lifetimes — the foundation that lets Rust guarantee memory safety without a garbage collector...
---

:::vi
Rust nổi tiếng với hệ thống **ownership** — cơ chế quản lý bộ nhớ tại compile-time mà không cần garbage collector.
:::

:::en
Rust is famous for its **ownership** system — compile-time memory management without a garbage collector.
:::

## // Ba quy tắc của Ownership {.lang-vi}

## // Three Rules of Ownership {.lang-en}

:::vi
1. Mỗi giá trị có đúng **một owner**
2. Tại một thời điểm chỉ có **một owner duy nhất**
3. Khi owner ra khỏi scope, giá trị bị **drop**
:::

:::en
1. Each value has exactly **one owner**
2. There can only be **one owner at a time**
3. When the owner goes out of scope, the value is **dropped**
:::

## // Move Semantics

```rust
let s1 = String::from("hello");
let s2 = s1; // s1 is moved to s2

// println!("{}", s1); // ERROR: s1 no longer valid
println!("{}", s2); // OK
```

:::vi
Rust **invalidate** biến gốc sau khi move, ngăn chặn hoàn toàn double-free bugs.
:::

:::en
Rust **invalidates** the original variable after a move, completely preventing double-free bugs.
:::

## // Borrowing

```rust
fn calculate_length(s: &String) -> usize {
    s.len()
}

fn main() {
    let s1 = String::from("hello");
    let len = calculate_length(&s1);
    println!("Length of '{}' is {}", s1, len);
}
```

## // Mutable References

:::vi
Rust cho phép **tối đa một mutable reference** tại một thời điểm:
:::

:::en
Rust allows **at most one mutable reference** at a time:
:::

```rust
let mut s = String::from("hello");

let r1 = &mut s;
// let r2 = &mut s; // ERROR: cannot borrow `s` as mutable more than once

r1.push_str(", world");
println!("{}", r1);
```

## // Lifetimes

```rust
fn longest<'a>(x: &'a str, y: &'a str) -> &'a str {
    if x.len() > y.len() { x } else { y }
}
```

:::vi
Lifetime annotation `'a` nói với compiler: "output reference sống ít nhất bằng thời gian ngắn nhất của hai input references".
:::

:::en
The lifetime annotation `'a` tells the compiler: "the output reference lives at least as long as the shorter of the two input references".
:::

> "Ownership is Rust's most unique feature, and it enables Rust to make memory safety guarantees without needing a garbage collector." — The Rust Book
