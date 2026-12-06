"""A tiny eval: does the agent keep pantry items OFF the shopping list?

Run it from the grocery-app folder:  python eval.py
"""
import json

from brain import make_shopping_list

# Test cases: meals where some ingredients are likely already in pantry.json.
TEST_MEALS = [
    "Tacos for 4.",
    "Fish tacos for 2 with fresh salsa.",
    "Guacamole and chips for a party of 6.",
    "Chicken burrito bowls for 3.",
    "Pho for 2 with lots of herbs and lime.",
]

with open("pantry.json") as f:
    PANTRY = json.load(f)["have"]

passed = 0
for meals in TEST_MEALS:
    shopping = make_shopping_list(meals)
    names = [item.name.lower() for item in shopping.items]

    # Which pantry items wrongly ended up on the list?
    # A pantry word counts as "leaked" if it appears inside any item name (e.g. "lime" in "limes").
    leaked = [p for p in PANTRY if any(p.rstrip("s") in name for name in names)]
    # 👉 YOU: a list of pantry words that appear inside any of the names

    ok = len(leaked) == 0
    passed += ok
    print("PASS" if ok else "FAIL", "|", meals, "| leaked:", leaked, "| already have:", shopping.already_have)

print()
print(f"Score: {passed}/{len(TEST_MEALS)} passed")
