# jsonschema-blood

Pure-Blood JSON Schema Draft 2020-12 validator (Blood package `jsonschema`, single dependency `regex`).

## Install

Add `jsonschema` to `package.blood`:

```blood
Package {
    name: "my_app"
    deps: [
        Dep { name: "jsonschema", source: .Git { url: "https://github.com/Hebilicious/jsonschema-blood.git", tag: "v0.1.1" } }
    ]
}
```

Then lock and fetch dependencies:

```sh
blood pkg lock && blood pkg fetch
```

## Quick example

```blood
let raw = std.json.Value.parse(r##"{
    "type": "object",
    "required": ["id", "tags"],
    "properties": {
        "id": { "type": "integer", "minimum": 1 },
        "tags": { "type": "array", "items": { "type": "string" }, "uniqueItems": true }
    },
    "additionalProperties": false
}"##)?

let schema = jsonschema.Schema.compile(raw)?
let instance = std.json.Value.parse(r##"{"id": 42, "tags": ["blood", "json"]}"##)?

assert schema.is_valid(instance)

let result = schema.validate(instance)
let basic_json = result.to_basic_json()
```

## Multi-document `Registry` and `format` assertions

By default, `format` is annotation-only per JSON Schema Draft 2020-12. Pass `CompileOptions` to register external `$id` documents and enable `format` assertions:

```blood
let reg = jsonschema.Registry.new()
reg.add(
    "https://example.com/common.json",
    std.json.Value.parse(r##"{
        "$defs": {
            "email": { "type": "string", "format": "email" }
        }
    }"##)?,
)

let raw = std.json.Value.parse(r##"{
    "type": "object",
    "required": ["contact"],
    "properties": {
        "contact": { "$ref": "https://example.com/common.json#/$defs/email" }
    }
}"##)?

let schema = jsonschema.Schema.compile_with(raw, jsonschema.CompileOptions {
    registry: .Some(reg),
    format_assertion: true,
})?

let res = schema.validate(std.json.Value.parse(r##"{"contact": "not-an-email"}"##)?)
assert !res.valid
// res.to_basic_json() emits Draft 2020-12 Basic output:
// {"valid":false,"errors":[{"instanceLocation":"/contact","keywordLocation":"/properties/contact/$ref/format","absoluteKeywordLocation":"https://example.com/common.json#/$defs/email/format","error":"string does not match format email"}]}
```

## Public API

- `Schema.compile(schema: std.json.Value) -> Schema fails { SchemaError }`
- `Schema.compile_with(schema: std.json.Value, opts: CompileOptions) -> Schema fails { SchemaError }`
- `Schema.validate(s: Schema, instance: std.json.Value) -> ValidationResult`
- `Schema.is_valid(s: Schema, instance: std.json.Value) -> bool`
- `Registry.new() -> Registry`
- `Registry.add(mut r: Registry, uri: str, schema: std.json.Value)`
- `CompileOptions { pub registry: Option<Registry> = .None, pub format_assertion: bool = false }`
- `ValidationResult { pub valid: bool, pub errors: Vec<ValidationError> }`
- `ValidationResult.to_basic_json(r: ValidationResult) -> std.json.Value`
- `ValidationError { pub instance_path: str, pub schema_path: str, pub keyword: str, pub message: str }` (`ValidationError.format`, `impl std.Show`)
- `SchemaError { pub path: str, pub message: str }` (`SchemaError.format`, `impl std.Show`)
- `json_equal(a: std.json.Value, b: std.json.Value) -> bool`
- `is_json_integer(v: std.json.Value) -> bool`

## Draft 2020-12 compliance

Tested against the vendored official [JSON Schema Test Suite](https://github.com/json-schema-org/JSON-Schema-Test-Suite) (`tests/draft2020-12`, commit `245a45a`):

- **Required Draft 2020-12 suite:** **1,300 / 1,300 passed (100%)** across all 46 files (385 groups, 0 skipped), including remote `$ref` resolution via `Registry`, built-in Draft 2020-12 meta-schemas, `$vocabulary`, `$dynamicRef`/`$dynamicAnchor`, `unevaluatedProperties`/`unevaluatedItems`, exact arbitrary-precision decimal arithmetic (`multipleOf`, numeric bounds), and Unicode regex property escapes.
- **Optional `format` assertion suite (`format_assertion: true`):** **661 / 661 passed (100%)** across all 14 supported formats (0 skipped):
  `date-time`, `date`, `time`, `duration`, `email`, `hostname` (including RFC 5891/5892 IDNA2008 A-label Punycode validation), `ipv4`, `ipv6`, `uri`, `uri-reference`, `uuid`, `json-pointer`, `relative-json-pointer`, and `regex`.

## Development

```sh
moon run verify
```
