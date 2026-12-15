import importlib.util
import pathlib
import unittest

MODULE_PATH = pathlib.Path(__file__).parents[1] / "bridge" / "input_bridge.py"
spec = importlib.util.spec_from_file_location("input_bridge", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class CreditDebouncerTests(unittest.TestCase):
    def setUp(self):
        self.debouncer = module.CreditDebouncer(0.25, 0.02)

    def qualified_press(self, name, start):
        self.debouncer.update(name, True, start)
        return self.debouncer.update(name, True, start + 0.021)

    def test_one_credit_per_hold(self):
        self.assertEqual(self.qualified_press("start", 1.0), "accepted")
        self.assertEqual(self.debouncer.update("start", True, 1.1), "holding")
        self.assertEqual(self.debouncer.credits, 1)

    def test_cross_source_press_inside_cooldown_is_rejected(self):
        self.assertEqual(self.qualified_press("start", 1.0), "accepted")
        self.assertEqual(self.qualified_press("cross", 1.1), "debounced")
        self.assertEqual(self.debouncer.rejected_bounces, 1)
        self.assertEqual(self.debouncer.credits, 1)

    def test_press_after_cooldown_is_accepted(self):
        self.assertEqual(self.qualified_press("start", 1.0), "accepted")
        self.debouncer.update("start", False, 1.1)
        self.assertEqual(self.qualified_press("cross", 1.3), "accepted")
        self.assertEqual(self.debouncer.credits, 2)

    def test_short_glitch_is_ignored(self):
        self.debouncer.update("start", True, 1.0)
        self.assertEqual(self.debouncer.update("start", False, 1.01), "idle")
        self.assertEqual(self.debouncer.credits, 0)
        self.assertEqual(self.debouncer.rejected_bounces, 0)


if __name__ == "__main__":
    unittest.main()
