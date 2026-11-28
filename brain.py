from typing import Literal

import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel

# Read ANTHROPIC_API_KEY from the .env file (if there is one) into the environment.
load_dotenv()

# The order aisles appear in a real store. Sorting is a job for code, not for Claude.
AISLE_ORDER = ["Produce", "Meat", "Dairy", "Bakery", "Pantry"]

SYSTEM_PROMPT = (
    "You are a grocery planning assistant. Combine ingredients across all meals into one list. "
    "Put each item in a supermarket aisle: Produce, Meat, Dairy, Bakery, or Pantry. "
    "List each product only once. Put no notes in the unit."
)


class Item(BaseModel):
    name: str
    amount: float
    unit: str
    aisle: Literal["Produce", "Meat", "Dairy", "Bakery", "Pantry"]
    for_meals: list[str]


class ShoppingList(BaseModel):
    items: list[Item]


client = anthropic.Anthropic()


def make_shopping_list(meals: str) -> ShoppingList:
    """Send the user's meals to Claude and get back a checked ShoppingList."""
    response = client.messages.parse(
        model="claude-opus-5-5",
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": meals}],
        output_format=ShoppingList,
    )
    if response.parsed_output is None:
        raise RuntimeError(f"Claude didn't return a list (stop_reason: {response.stop_reason})")
    return response.parsed_output


def print_by_aisle(shopping: ShoppingList) -> None:
    for aisle in AISLE_ORDER:
        items = [item for item in shopping.items if item.aisle == aisle]
        if not items:
            continue
        print()
        print(aisle.upper())
        for item in items:
            meals = ", ".join(item.for_meals)
            print(f"  [ ] {item.amount:g} {item.unit} {item.name}   ({meals})")


# This part only runs when you start the file directly (python brain.py),
# not when another file imports it (like app.py does).
if __name__ == "__main__":
    print_by_aisle(make_shopping_list("Tacos for 4 on Monday, pasta night for 2 on Wednesday."))
