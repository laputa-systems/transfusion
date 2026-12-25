<div align="center">

# bjsonpath

**RFC 9535 JSONPath, implemented from scratch in Blood.**

[![JSONPath CTS](https://img.shields.io/badge/compliance-753%2F753-brightgreen)](cts/cts.json)
[![vs Rust](https://img.shields.io/badge/vs%20Rust%20serde__json__path-2.75%C3%97-blue)](#benchmarks)
[![vs Python](https://img.shields.io/badge/vs%20Python%20jsonpath--ng-25%C3%97-blue)](#benchmarks)
[![License](https://img.shields.io/badge/license-MIT-black)](LICENSE)

</div>

`bjsonpath` is a small native JSONPath engine and CLI written in Blood. It passes all 753 cases of the official RFC 9535 compliance suite — including the 270 selectors that must be rejected — and is the fastest implementation in a 50-case, 3-dataset benchmark against 8 other JSONPath libraries.

<div align="center">
  <img src="assets/bjsonpath-card.png" width="760" alt="bjsonpath card: 753/753 RFC 9535 compliance, 2.75x faster than Rust serde_json_path">
</div>

```sh
blood build --release --opt 3 -o bjsonpath

echo '{"store":{"book":[{"title":"A","price":5},{"title":"B","price":15}]}}' \
  | ./bjsonpath '$.store.book[?@.price < 10].title'
# ["A"]
```

## Benchmarks

**50 cases · 3 documents (12.7 MB, 12.0 MB, 5.8 MB) · 9 implementations.** Every engine ran every case end-to-end (startup + file read + JSON parse + query + output). The table below covers the 41 cases where all 9 engines returned identical results; medians of 3 runs for Blood and 2 for competitors, stdout discarded.

| Engine | Total time | Speedup vs Blood (total) | Speedup vs Blood (geo mean) |
|---|---:|---:|---:|
| **bjsonpath** (Blood 0.0.20) | **1.301 s** | — | — |
| Rust `serde_json_path` 0.7.2 | 3.570 s | 2.75× | 2.62× |
| Go `ohler55/ojg` 1.28.10 | 7.543 s | 5.80× | 3.94× |
| Node `jsonpath-plus` 11.3.0 | 8.876 s | 6.82× | 4.69× |
| Go `theory/jsonpath` 0.20.0 | 9.919 s | 7.63× | 7.53× |
| Java Jayway 2.9.0 | 12.477 s | 9.59× | 9.13× |
| Node `jsonpath` 1.3.0 | 13.587 s | 10.45× | 6.54× |
| Python `jsonpath-ng` 1.18.0 | 32.449 s | 24.95× | 12.78× |
| Python `python-jsonpath` 2.4.1 | 55.367 s | 42.57× | 21.78× |

- Blood wins every one of the 41 common cases, from **1.65×** (closest: Rust) to **168.52×**.
- Blood finishes all 50 cases in **1.556 s** total. The other 9 cases are ones where at least one competitor errored or returned different output: Python `jsonpath-ng` 48/50, Node `jsonpath-plus` 47/50, Node `jsonpath` 47/50, Java Jayway 42/50; Rust, Go and `python-jsonpath` also pass 50/50.
- Rust `serde_json_path` is the closest competitor in every category (Blood is 2.4–2.9× faster there). Recursive filters are the biggest win: 77× geomean vs `jsonpath-ng`, 135× vs `python-jsonpath`.

Full setup, per-category table, coverage details, mismatch notes, and reproduction steps: **[bench/README.md](bench/README.md)** · raw data: [`bench/suite_results.json`](bench/suite_results.json).

## Compliance

```
$ python3 cts_harness.py
PASS 753/753
```

Every case checks both the value nodelist and its normalized paths. The 270 `invalid_selector` cases are verified through `--validate`; the 9 cases with unspecified object order are checked against the suite's allowed result sets.

<details>
<summary>Cases by tag</summary>

| Tag | Passed | Tag | Passed |
|---|---:|---|---:|
| boundary | 34/34 | match | 34/34 |
| case | 9/9 | search | 36/36 |
| count | 23/23 | slice | 74/74 |
| filter | 3/3 | unicode | 105/105 |
| function | 126/126 | value | 9/9 |
| index | 36/36 | whitespace | 210/210 |
| length | 25/25 | | |

</details>

`blood test` runs 4 unit tests on top of the CTS.

## Usage

```
bjsonpath [--paths] [--validate] [--query-file FILE] QUERY [FILE]
```

| Flag | Description |
|---|---|
| `--paths` | Print each match's normalized path instead of its value |
| `--validate` | Parse the selector only; exit `0` if valid, non-zero otherwise |
| `--query-file FILE` | Read the selector from a file (for selectors containing NUL bytes) |

`FILE` defaults to stdin. Exit codes: `0` success, `1` I/O or invalid JSON document, `2` invalid JSONPath selector.

```sh
./bjsonpath '$.users[?@.age > 30].name' users.json
./bjsonpath --paths '$..book[*].title' store.json
./bjsonpath --validate '$.a[' || echo "invalid selector"
```

## Features

| Area | Support |
|---|---|
| Paths | `$`, `@`, child segments, descendant `..`, dot/bracket names, quoted names with full escape and surrogate-pair rules, wildcard `*` |
| Array selectors | Index (negative, I-JSON exact range), slices `start:end:step` with negative steps, unions, wildcards |
| Filters | OR / AND / NOT, parentheses, comparisons (`== != < <= > >=`), existence tests, deep equality/ordering, nested filters |
| Functions | `length`, `count`, `match`, `search`, `value`, with RFC type checking |
| Regex | I-Regexp subset incl. groups, classes, escapes, quantifiers, `\p{Lu}` / `\P{Lu}`; dot excludes CR/LF |
| Output | Compact JSON values or canonical normalized paths |

## How it's fast

- A hand-written JSON arena parser with zero-copy string and number slices.
- Allocation-free singular paths in filters (`@.address.country`), and container-only predicates skip scalar candidates.
- Direct traversal paths for `$..name` and `$..[?(...)]` instead of generic selector dispatch.
- Single-threaded; no unsafe code.

## Project layout

```
main.blood          parser, arena JSON parser, evaluator, I-Regexp, CLI
main_tests.blood    Blood unit tests
cts_harness.py      official JSONPath CTS runner
cts/                upstream compliance suite (BSD-2-Clause)
bench/              broad suite, competitor harnesses, stress test, raw results
assets/             social card (PNG + HTML source + fonts)
```

## Status

Experimental and built against **Blood 0.0.20**, which is pre-alpha. This is a standalone community project, not part of the Blood repository. On the 59 MB stress document, peak RSS was ~296 MB (Python `jsonpath-ng` ~420 MB, Node `jsonpath-plus` ~379 MB); small documents are startup-bound (6.8 ms vs 47.5 ms Python, 37.9 ms Node).

## License

[MIT](LICENSE). The bundled compliance suite in `cts/` is BSD-2-Clause.
