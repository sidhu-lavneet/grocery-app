"""An A/B eval: which pantry design keeps pantry items OFF the shopping list?

  Design A ("check"): code matches item names against the pantry.
  Design B ("list"):  Claude gets the whole pantry and does the matching itself.

Run it from the grocery-app folder:  python eval.py
"""
from brain import COST, make_shopping_list

# Answer keys: for each meal, words that must NOT appear on the list,
# because pantry.json already has them (synonyms included: coriander = cilantro).
TEST_CASES = [
    ("Tacos for 4.", ["onion", "salsa", "taco seasoning", "cilantro", "lime"]),
    ("Guacamole and chips for a party of 6.", ["onion", "lime", "cilantro"]),
    ("Chicken curry for 4 with lots of fresh coriander.", ["onion", "coriander", "cilantro"]),
    ("Pico de gallo and fish tacos for 2.", ["onion", "lime", "cilantro", "salsa"]),
]


def run(design: str) -> int:
    passed = 0
    for meals, must_not_buy in TEST_CASES:
        shopping = make_shopping_list(meals, design=design)
        names = [item.name.lower() for item in shopping.items]

        # A forbidden word "leaks" if it appears inside any item name (plural trimmed).
        leaked = [w for w in must_not_buy if any(w.rstrip("s") in name for name in names)]

        ok = len(leaked) == 0
        passed += ok
        print("PASS" if ok else "FAIL", "|", meals, "| leaked:", leaked, "| already have:", shopping.already_have)
    return passed


scores = {}
costs = {}
for design in ["check", "list"]:
    print(f"\n=== Design: {design} ===")
    COST["total"] = 0.0
    scores[design] = run(design)
    costs[design] = COST["total"]

print()
for design, score in scores.items():
    print(f"{design:>6}: {score}/{len(TEST_CASES)} passed   cost ${costs[design]:.3f}")
