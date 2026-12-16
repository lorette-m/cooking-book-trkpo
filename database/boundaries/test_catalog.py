import unittest

from dishes import catalog


class CatalogTest(unittest.TestCase):
    def test_distinct_recipes(self):
        recipes = list(catalog())
        self.assertEqual(len(recipes), 1001)
        self.assertEqual(len({title for _, title, _, _ in recipes}), len(recipes))
        self.assertEqual(len({frozenset(foods) for _, _, foods, _ in recipes}), len(recipes))
        self.assertEqual(recipes, list(catalog()))

    def test_filters(self):
        recipes = list(catalog())
        self.assertEqual(len({dish.meal for dish, *_ in recipes}), 4)
        self.assertEqual(len({dish.category for dish, *_ in recipes}), 6)
        salmon = {title for _, title, foods, _ in recipes if "лосось" in foods}
        mango = {title for _, title, foods, _ in recipes if "манго" in foods}
        self.assertTrue(salmon and mango and salmon.isdisjoint(mango))

    def test_ingredients_match_instructions(self):
        for dish, title, foods, steps in catalog():
            self.assertEqual(len(foods), len(set(foods)))
            main, accent = foods[-2:]
            self.assertIn(dish.main[main], title)
            self.assertIn(dish.accent[accent], title)
            self.assertIn(main, " ".join(steps))
            self.assertIn(accent, " ".join(steps))
