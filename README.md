# mutation-coverage

![Python](https://img.shields.io/badge/python-3.9%2B-blue) ![License](https://img.shields.io/badge/license-MIT-green) ![stdlib only](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)

**Find semantically weak tests by injecting AST mutations into your Python code.**

Standard coverage tools tell you *which lines* were executed. Mutation testing tells you *whether your tests actually verify the logic*. `mutation-coverage` automatically rewrites your code with subtle bugs (flipped comparisons, swapped operators, inverted booleans) then runs your test suite. If the tests still pass — the mutation **survived** — you have a gap in your test semantics.

```
mutation-coverage: analyzing example_calculator.py
  Test command: python -m unittest tests.test_calculator
  Found 18 possible mutations, testing 18...

============================================================
  Mutation Testing Report: example_calculator.py
============================================================
  Mutations tested : 18
  Killed (caught)  : 15  ✓
  Survived (missed): 3   ✗
  Mutation Score   : 83.3%

  Surviving mutations (gaps in your tests):
    • Line  22: Compare: Lt → Eq
    • Line  24: Compare: Gt → Eq
    • Line  33: BoolOp: And → Or
============================================================
```

## How it works

1. Parse your source file into an AST
2. Walk the tree and generate mutants: `>` → `<`, `+` → `-`, `and` → `or`, etc.
3. Temporarily replace the source file with each mutant
4. Run your test suite against each mutant
5. Report which mutants **survived** (tests passed despite the bug)

Mutation operators supported:
- **Compare**: `==`, `!=`, `<`, `<=`, `>`, `>=` swaps
- **BinOp**: `+`, `-`, `*`, `/`, `//`, `%`, `**` swaps
- **BoolOp**: `and` ↔ `or`

## Install

No dependencies — pure Python 3.9+ stdlib.

```bash
git clone https://github.com/sushii15/mutation-coverage.git
cd mutation-coverage
```

## Usage

```bash
# Basic usage
python mutcov.py mymodule.py --test "python -m pytest tests/"

# With unittest
python mutcov.py calculator.py --test "python -m unittest tests.test_calc"

# Verbose (show each mutation result)
python mutcov.py mymodule.py --test "python -m pytest tests/" --verbose

# Limit number of mutations tested (faster CI)
python mutcov.py mymodule.py --test "python -m pytest" --max 30
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--test` | required | Test command to run (quoted string) |
| `--max` | 50 | Maximum number of mutations to test |
| `--timeout` | 20 | Seconds allowed per test run |
| `--verbose` / `-v` | false | Show each mutation result inline |

## Run the example

```bash
# Run the included example
python mutcov.py example_calculator.py \
  --test "python -m unittest tests.test_calculator" \
  --verbose
```

## Run the self-tests

```bash
python -m unittest test_mutcov -v
```

## Why mutation testing?

| Tool | What it measures |
|------|-----------------|
| `coverage.py` | Lines executed |
| `mutation-coverage` | **Logic actually verified** |

A function can have 100% line coverage and still pass when you swap `>` for `<`. Mutation testing catches that.

## Contributing

Pull requests welcome. Ideas for new mutation operators:

- Return value negation (`return x` → `return -x`)
- Constant replacement (`return True` → `return False`)
- Off-by-one (`range(n)` → `range(n-1)`)

```bash
git clone https://github.com/sushii15/mutation-coverage.git
cd mutation-coverage
python -m unittest test_mutcov -v
```

## License

MIT © 2026 sushii15
