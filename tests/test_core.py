import unittest

from multi_value_map_py import MultiValueMap, OrderedMultiValueMap


class MultiValueMapTests(unittest.TestCase):
    def test_add_accumulates_values(self):
        m = MultiValueMap()
        m.add("a", 1)
        m.add("a", 2)
        m.add("b", 3)
        self.assertEqual(m.get("a"), [1, 2])
        self.assertEqual(m.get("b"), [3])

    def test_get_missing_key_returns_empty_list(self):
        m = MultiValueMap()
        self.assertEqual(m.get("nope"), [])

    def test_get_returns_a_copy(self):
        m = MultiValueMap()
        m.add("a", 1)
        result = m.get("a")
        result.append(99)
        self.assertEqual(m.get("a"), [1])

    def test_get_one_returns_first_or_default(self):
        m = MultiValueMap()
        m.add("a", 1)
        m.add("a", 2)
        self.assertEqual(m.get_one("a"), 1)
        self.assertEqual(m.get_one("missing"), None)
        self.assertEqual(m.get_one("missing", default=0), 0)

    def test_set_replaces_existing_values(self):
        m = MultiValueMap()
        m.add("a", 1)
        m.add("a", 2)
        m.set("a", [7, 8])
        self.assertEqual(m.get("a"), [7, 8])

    def test_set_empty_marks_key_present(self):
        m = MultiValueMap()
        m.set("a", [])
        self.assertIn("a", m)
        self.assertEqual(m.get("a"), [])

    def test_remove_first_occurrence(self):
        m = MultiValueMap()
        m.add("a", 1)
        m.add("a", 2)
        m.add("a", 1)
        self.assertTrue(m.remove("a", 1))
        self.assertEqual(m.get("a"), [2, 1])

    def test_remove_missing_value_returns_false(self):
        m = MultiValueMap()
        m.add("a", 1)
        self.assertFalse(m.remove("a", 2))
        self.assertFalse(m.remove("absent", 1))

    def test_remove_last_value_drops_key(self):
        m = MultiValueMap()
        m.add("a", 1)
        self.assertTrue(m.remove("a", 1))
        self.assertNotIn("a", m)
        self.assertEqual(len(m), 0)

    def test_remove_all_returns_values_and_drops_key(self):
        m = MultiValueMap()
        m.add("a", 1)
        m.add("a", 2)
        self.assertEqual(m.remove_all("a"), [1, 2])
        self.assertNotIn("a", m)
        self.assertEqual(m.remove_all("a"), [])

    def test_len_counts_keys_not_values(self):
        m = MultiValueMap()
        m.add("a", 1)
        m.add("a", 2)
        m.add("b", 3)
        self.assertEqual(len(m), 2)
        self.assertEqual(m.total_values(), 3)

    def test_iteration_is_insertion_order(self):
        m = MultiValueMap()
        m.add("b", 1)
        m.add("a", 2)
        m.add("b", 3)
        self.assertEqual(list(m), ["b", "a"])
        self.assertEqual(m.keys(), ["b", "a"])

    def test_items_and_values_are_copies(self):
        m = MultiValueMap()
        m.add("a", 1)
        items = m.items()
        items[0][1].append(99)
        self.assertEqual(m.get("a"), [1])
        values = m.values()
        values[0].append(99)
        self.assertEqual(m.get("a"), [1])

    def test_constructor_accepts_pairs(self):
        m = MultiValueMap([("a", 1), ("a", 2), ("b", 3)])
        self.assertEqual(m.get("a"), [1, 2])
        self.assertEqual(m.get("b"), [3])

    def test_constructor_accepts_dict(self):
        m = MultiValueMap({"a": 1, "b": 2})
        self.assertEqual(m.get("a"), [1])
        self.assertEqual(m.get("b"), [2])

    def test_clear_empties_map(self):
        m = MultiValueMap()
        m.add("a", 1)
        m.clear()
        self.assertEqual(len(m), 0)
        self.assertEqual(m.get("a"), [])

    def test_repr_is_informative(self):
        m = MultiValueMap()
        m.add("a", 1)
        self.assertEqual(repr(m), "MultiValueMap([('a', [1])])")


class OrderedMultiValueMapTests(unittest.TestCase):
    def test_add_ignores_duplicate_values(self):
        m = OrderedMultiValueMap()
        m.add("a", 1)
        m.add("a", 1)
        m.add("a", 2)
        self.assertEqual(m.get("a"), [1, 2])

    def test_duplicate_check_is_per_key(self):
        m = OrderedMultiValueMap()
        m.add("a", 1)
        m.add("b", 1)
        self.assertEqual(m.get("a"), [1])
        self.assertEqual(m.get("b"), [1])

    def test_remove_then_re_add_works(self):
        m = OrderedMultiValueMap()
        m.add("a", 1)
        m.remove("a", 1)
        m.add("a", 1)
        self.assertEqual(m.get("a"), [1])

    def test_set_bypasses_deduplication(self):
        # set() is documented as a wholesale replacement, so it does not
        # apply the add() deduplication rule.
        m = OrderedMultiValueMap()
        m.set("a", [1, 1, 2])
        self.assertEqual(m.get("a"), [1, 1, 2])


if __name__ == "__main__":
    unittest.main()
