"""
mutation_coverage - Python mutation testing framework using stdlib only.
Finds semantically weak tests by injecting AST mutations and running the test suite.
"""

import ast
import copy
import os
import subprocess
import sys
import tempfile
import textwrap
from dataclasses import dataclass, field
from typing import List, Optional


# ── Mutation operators ────────────────────────────────────────────────────────

COMPARE_MUTATIONS = {
    ast.Eq: [ast.NotEq, ast.Lt, ast.Gt],
    ast.NotEq: [ast.Eq],
    ast.Lt: [ast.LtE, ast.Gt, ast.Eq],
    ast.LtE: [ast.Lt, ast.Gt, ast.Eq],
    ast.Gt: [ast.GtE, ast.Lt, ast.Eq],
    ast.GtE: [ast.Gt, ast.Lt, ast.Eq],
}

BINOP_MUTATIONS = {
    ast.Add: [ast.Sub, ast.Mult],
    ast.Sub: [ast.Add, ast.Mult],
    ast.Mult: [ast.Add, ast.Sub],
    ast.Div: [ast.Mult, ast.FloorDiv],
    ast.FloorDiv: [ast.Div, ast.Mult],
    ast.Mod: [ast.Mult, ast.Add],
    ast.Pow: [ast.Mult],
}

BOOLOP_MUTATIONS = {
    ast.And: [ast.Or],
    ast.Or: [ast.And],
}


@dataclass
class Mutation:
    description: str
    lineno: int
    original: str
    mutant: str


@dataclass
class MutationResult:
    mutation: Mutation
    survived: bool
    error: Optional[str] = None


@dataclass
class MutationReport:
    source_file: str
    total: int = 0
    killed: int = 0
    survived: int = 0
    errors: int = 0
    results: List[MutationResult] = field(default_factory=list)

    @property
    def score(self) -> float:
        if self.total == 0:
            return 0.0
        return self.killed / self.total * 100


# ── AST mutator ───────────────────────────────────────────────────────────────

class MutantGenerator(ast.NodeVisitor):
    def __init__(self, source_tree):
        self._tree = source_tree
        self._mutations = []

    def generate(self):
        self.visit(self._tree)
        return self._mutations

    def _make_mutant(self, original_node, replacement_op, op_class, description, lineno):
        mutated = copy.deepcopy(self._tree)
        for mnode in ast.walk(mutated):
            if not hasattr(mnode, 'lineno') or mnode.lineno != lineno:
                continue
            if isinstance(mnode, op_class) and isinstance(original_node, op_class):
                if isinstance(mnode, ast.Compare) and isinstance(original_node, ast.Compare):
                    for i, op in enumerate(mnode.ops):
                        if type(op) == type(list(COMPARE_MUTATIONS.keys())[0]) or True:
                            for j, orig_op in enumerate(original_node.ops):
                                if type(mnode.ops[j]) == type(orig_op) and j < len(mnode.ops):
                                    mnode.ops[j] = replacement_op()
                                    break
                            break
        return mutated

    def visit_Compare(self, node):
        for i, op in enumerate(node.ops):
            op_type = type(op)
            if op_type in COMPARE_MUTATIONS:
                for replacement_type in COMPARE_MUTATIONS[op_type]:
                    mutated = copy.deepcopy(self._tree)
                    found = False
                    for mnode in ast.walk(mutated):
                        if (isinstance(mnode, ast.Compare)
                                and hasattr(mnode, 'lineno')
                                and mnode.lineno == node.lineno
                                and len(mnode.ops) > i
                                and type(mnode.ops[i]) == op_type
                                and not found):
                            mnode.ops[i] = replacement_type()
                            found = True
                            break
                    if found:
                        self._mutations.append((mutated, Mutation(
                            description=f"Compare: {op_type.__name__} → {replacement_type.__name__}",
                            lineno=node.lineno,
                            original=op_type.__name__,
                            mutant=replacement_type.__name__,
                        )))
        self.generic_visit(node)

    def visit_BinOp(self, node):
        op_type = type(node.op)
        if op_type in BINOP_MUTATIONS:
            for replacement_type in BINOP_MUTATIONS[op_type]:
                mutated = copy.deepcopy(self._tree)
                found = False
                for mnode in ast.walk(mutated):
                    if (isinstance(mnode, ast.BinOp)
                            and hasattr(mnode, 'lineno')
                            and mnode.lineno == node.lineno
                            and type(mnode.op) == op_type
                            and not found):
                        mnode.op = replacement_type()
                        found = True
                        break
                if found:
                    self._mutations.append((mutated, Mutation(
                        description=f"BinOp: {op_type.__name__} → {replacement_type.__name__}",
                        lineno=node.lineno,
                        original=op_type.__name__,
                        mutant=replacement_type.__name__,
                    )))
        self.generic_visit(node)

    def visit_BoolOp(self, node):
        op_type = type(node.op)
        if op_type in BOOLOP_MUTATIONS:
            for replacement_type in BOOLOP_MUTATIONS[op_type]:
                mutated = copy.deepcopy(self._tree)
                found = False
                for mnode in ast.walk(mutated):
                    if (isinstance(mnode, ast.BoolOp)
                            and hasattr(mnode, 'lineno')
                            and mnode.lineno == node.lineno
                            and type(mnode.op) == op_type
                            and not found):
                        mnode.op = replacement_type()
                        found = True
                        break
                if found:
                    self._mutations.append((mutated, Mutation(
                        description=f"BoolOp: {op_type.__name__} → {replacement_type.__name__}",
                        lineno=node.lineno,
                        original=op_type.__name__,
                        mutant=replacement_type.__name__,
                    )))
        self.generic_visit(node)


# ── Runner ────────────────────────────────────────────────────────────────────

def run_tests(test_command, timeout=30):
    try:
        result = subprocess.run(
            test_command,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return result.returncode == 0, result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return False, "timeout"
    except Exception as e:
        return False, str(e)


def mutate_and_test(source_file, test_command, max_mutations=50, timeout=20, verbose=False):
    report = MutationReport(source_file=source_file)

    with open(source_file) as f:
        source = f.read()
        orig_content = source

    tree = ast.parse(source, filename=source_file)
    generator = MutantGenerator(tree)
    all_mutations = generator.generate()

    if not all_mutations:
        print("  No mutable nodes found.")
        return report

    mutations_to_test = all_mutations[:max_mutations]
    print(f"  Found {len(all_mutations)} possible mutations, testing {len(mutations_to_test)}...")

    for mutated_tree, mutation in mutations_to_test:
        report.total += 1

        try:
            ast.fix_missing_locations(mutated_tree)
            mutant_source = ast.unparse(mutated_tree)
        except Exception as e:
            report.errors += 1
            report.results.append(MutationResult(mutation=mutation, survived=False, error=str(e)))
            continue

        try:
            with open(source_file, 'w') as f:
                f.write(mutant_source)

            passed, output = run_tests(test_command, timeout=timeout)
            survived = passed

            result = MutationResult(mutation=mutation, survived=survived)
            report.results.append(result)

            if survived:
                report.survived += 1
                if verbose:
                    print(f"    SURVIVED  line {mutation.lineno}: {mutation.description}")
            else:
                report.killed += 1
                if verbose:
                    print(f"    killed    line {mutation.lineno}: {mutation.description}")

        finally:
            with open(source_file, 'w') as f:
                f.write(orig_content)

    return report


def print_report(report):
    print()
    print("=" * 60)
    print(f"  Mutation Testing Report: {os.path.basename(report.source_file)}")
    print("=" * 60)
    print(f"  Mutations tested : {report.total}")
    print(f"  Killed (caught)  : {report.killed}  ✓")
    print(f"  Survived (missed): {report.survived}  ✗")
    if report.errors:
        print(f"  Errors           : {report.errors}")
    print(f"  Mutation Score   : {report.score:.1f}%")
    print()
    if report.survived > 0:
        print("  Surviving mutations (gaps in your tests):")
        for r in report.results:
            if r.survived:
                print(f"    • Line {r.mutation.lineno:4d}: {r.mutation.description}")
    print("=" * 60)


def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="mutation-coverage: find semantically weak tests via AST mutation testing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""
          Examples:
            python mutcov.py calculator.py --test "python -m pytest tests/"
            python mutcov.py mymodule.py --test "python -m unittest tests.test_module" -v
        """),
    )
    parser.add_argument("source", help="Python source file to mutate")
    parser.add_argument("--test", required=True, help="Test command to run (quoted string)")
    parser.add_argument("--max", type=int, default=50, help="Max mutations (default: 50)")
    parser.add_argument("--timeout", type=int, default=20, help="Seconds per test run")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    if not os.path.exists(args.source):
        print(f"Error: {args.source} not found")
        sys.exit(1)

    print(f"\nmutation-coverage: analyzing {args.source}")
    print(f"  Test command: {args.test}")

    report = mutate_and_test(
        source_file=args.source,
        test_command=args.test.split(),
        max_mutations=args.max,
        timeout=args.timeout,
        verbose=args.verbose,
    )
    print_report(report)


if __name__ == "__main__":
    main()
