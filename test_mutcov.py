"""Tests for mutation-coverage framework itself."""
import ast
import sys
import os
import unittest

sys.path.insert(0, '/tmp/mutation-coverage')
from mutcov import MutantGenerator, MutationReport, mutate_and_test

class TestMutantGenerator(unittest.TestCase):
    def _gen(self, source):
        tree = ast.parse(source)
        g = MutantGenerator(tree)
        return g.generate()

    def test_compare_mutation(self):
        muts = self._gen("x = a > b")
        self.assertGreater(len(muts), 0)
        descs = [m.description for _, m in muts]
        self.assertTrue(any("Gt" in d for d in descs))

    def test_binop_mutation(self):
        muts = self._gen("x = a + b")
        self.assertGreater(len(muts), 0)
        descs = [m.description for _, m in muts]
        self.assertTrue(any("Add" in d for d in descs))

    def test_boolop_mutation(self):
        muts = self._gen("x = a and b")
        self.assertGreater(len(muts), 0)
        descs = [m.description for _, m in muts]
        self.assertTrue(any("And" in d for d in descs))

    def test_no_mutations_on_simple_assign(self):
        muts = self._gen("x = 42")
        self.assertEqual(len(muts), 0)

    def test_multiple_mutations(self):
        muts = self._gen("x = (a + b) > (c - d)")
        self.assertGreater(len(muts), 2)

    def test_mutation_report_score(self):
        r = MutationReport(source_file="test.py", total=10, killed=7, survived=3)
        self.assertAlmostEqual(r.score, 70.0)

    def test_mutation_report_zero_total(self):
        r = MutationReport(source_file="test.py")
        self.assertEqual(r.score, 0.0)

    def test_mutated_tree_is_valid_ast(self):
        source = "def f(a, b): return a + b"
        muts = self._gen(source)
        self.assertGreater(len(muts), 0)
        for mutated_tree, _ in muts:
            ast.fix_missing_locations(mutated_tree)
            code = ast.unparse(mutated_tree)
            # Should be parseable
            ast.parse(code)

if __name__ == '__main__':
    unittest.main()
