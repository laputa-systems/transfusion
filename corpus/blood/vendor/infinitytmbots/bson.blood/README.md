# bson

Read and write [BSON](https://bsonspec.org) and MongoDB Extended JSON in [Blood](https://blood-lang.org/). Use `bson.Document` for individual fields or `@derive(bson.Model)` to decode a whole struct. For a database connection, use [mongo](https://github.com/infinitytmbots/mongo.blood).

[Documentation](https://infinitytmbots.github.io/bson.blood/) · [API reference](docs/reference/index.md) · [BSON corpus tests](#testing)

## Get started

This release targets Blood 0.0.21. The compiler is in pre-alpha and can introduce breaking changes. The package has no dependencies and requests no capabilities.

```sh
blood pkg add github:infinitytmbots/bson.blood@v0.1.1 --name bson
blood pkg lock
```

Save this as `main.blood` in a package named `app`.

```rust
namespace app

pub fn main() fails { std.sys.IoError, bson.Error } {
    provide { std.sys.Host } {
        let ada = bson.doc().with("name", "Ada").with("born", 1815i32)
        let bytes = ada.to_bytes()?
        let back = bson.Document.from_bytes(bytes)?
        std.sys.Stdio.write_out("${back.get<str>("name")?}: $back\n")?
    }
}
```

Run `blood run` to print `Ada: {"name":"Ada","born":1815}`. The `i32` suffix on `1815` selects a 32-bit BSON integer.

## Examples

### Read a field

`get<i64>` can read a 32-bit integer without losing precision. Request a string instead and the error names the field. Use `Option` for a field that might be missing.

```rust
test "lookups" {
    let order = bson.doc().with("total", 40i32).with("ship", bson.doc().with("zip", 75001i32))
    assert order.get<i64>("total")? == 40
    assert order.get<Option<str>>("note")? == .None
    let failed = try order.get<str>("total")
    assert failed is .Err(e) && "$e" == "field `total`: expected a string, found int"
}
```

Documents preserve field order and duplicate keys. A lookup returns the first match.

### Map documents to structs

The `User` below stores `id` as `_id` and leaves out `phone` when it is `.None`. A missing `plan` decodes as `.Free`. [Struct mapping](docs/structs.md) also covers enums and missing fields.

```rust
@derive(Copy, Eq, bson.Model)
enum Plan { Free, Paid }

@derive(Eq, bson.Model)
struct User {
    @bson.Model(rename: "_id")
    id: i32,
    name: str,
    plan: Plan = .Free,
    @bson.Model(skip_none)
    phone: Option<str>,
}

test "structs" {
    let ada = User { id: 1, name: "Ada", plan: .Paid, phone: .None }
    let d = bson.to_document(ada)?
    assert "$d" == r#"{"_id":1,"name":"Ada","plan":"Paid"}"#
    assert bson.from_document<User>(d)? == ada
}
```

### Read without copying

`RawDocument` borrows the input bytes. A lookup checks the fields it passes and stops at the first match.

```rust
test "in place" {
    let bytes = bson.doc().with("skip", "a long text").with("count", 3i32).to_bytes()?
    let count = bson.RawDocument.new(bytes)?.get("count")?
    assert count is .Some(n) && n.as_i64() == .Some(3)
}
```

Call `validate()` to check the rest of the document, including nested values. To bound the size, depth or field count when decoding, pass `bson.DecodeOptions` to `from_bytes_with` or `from_json_with`. See [input limits](docs/untrusted-input.md).

### Extended JSON

The relaxed form prints `5`. The canonical form records that it was a 32-bit integer. `from_json` accepts both.

```rust
test "JSON" {
    let d = bson.Document.from_json(r#"{"n": 5, "at": {"$date": "2026-12-23T00:00:00Z"}}"#)?
    assert d.to_json() == r#"{"n":5,"at":{"$date":"2026-12-23T00:00:00Z"}}"#
    assert d.to_canonical_json() == r#"{"n":{"$numberInt":"5"},"at":{"$date":{"$numberLong":"1797984000000"}}}"#
}
```

## Reference

- `Vec<u8>` becomes an array of numbers. Use `bson.Binary` for a byte string. See the [type mapping](docs/documents.md#types).
- When [building a document](docs/documents.md), write operators as raw strings such as `r"$set"` to avoid interpolation.
- [`ObjectIdGenerator`](docs/reference/objectid.md#objectidgenerator) takes the timestamp and random bytes from your code.

<details>
<summary>Rust bson equivalents</summary>

| [`bson` crate](https://docs.rs/bson) | This library |
|---|---|
| `doc! { "a": 1 }` | `bson.doc().with("a", 1i32)` |
| `Bson` | `bson.Value` |
| `#[derive(Serialize, Deserialize)]` | `@derive(bson.Model)` |
| `serialize_to_document`, `deserialize_from_document` | `bson.to_document`, `bson.from_document` |
| `RawDocument` | `bson.RawDocument` |
| `into_canonical_extjson` | `to_canonical_json` |

</details>

## Testing

Run `blood check`, `blood lint` and `blood test` in the checkout. By default the tests skip MongoDB's external corpus. To include it, point `MONGODB_SPECS` at a checkout of [the revision used in CI](https://github.com/mongodb/specifications/tree/49d9ac24315a5d4b3d0ab367bdc42b4374dd5e6d).

```sh
MONGODB_SPECS=/path/to/specifications blood test --show-output
```

The [corpus test](corpus_tests.blood) checks valid documents, malformed BSON and Extended JSON parse errors. [Linux CI](.github/workflows/ci.yml) also runs the readers under AddressSanitizer.

[Changelog](CHANGELOG.md) · [Issues](https://github.com/infinitytmbots/bson.blood/issues) · [MIT license](LICENSE) · Independent of MongoDB and the Blood team.
