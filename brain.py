import json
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
    "List each product only once. Put no notes in the unit. "
    "Before you answer, check the pantry. Leave items the user already has off the list "
    "and put them in already_have instead."
)

# The tool "menu card": all Claude ever sees of the pantry check.
CHECK_PANTRY_TOOL = {
    "name": "check_pantry",
    "description": "Use this before building a shopping list. Give it the ingredients you plan to buy, and it tells you which ones the user already has at home, so you can leave those off the list.",
    "input_schema": {
        "type": "object",
        "properties": {"items": {"type": "array", "items": {"type": "string"}}},
        "required": ["items"],
    },
}


def check_pantry(items: list[str]) -> list[str]:
    """The real function. Claude never sees this code."""
    with open("pantry.json") as f:
        have = json.load(f)["have"]
    return [item for item in items if any(h.rstrip("s") in item.lower() for h in have)]


class Item(BaseModel):
    name: str
    amount: float
    unit: str
    aisle: Literal["Produce", "Meat", "Dairy", "Bakery", "Pantry"]
    for_meals: list[str]



class ShoppingList(BaseModel):
    items: list[Item]
    already_have: list[str]

client = anthropic.Anthropic()


def make_shopping_list(meals: str) -> ShoppingList:
    """The agent loop: Claude checks the pantry, then returns a checked ShoppingList."""
    messages = [{"role": "user", "content": meals}]

    while True:
        response = client.messages.parse(
            model="claude-opus-5-5",
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            tools=[CHECK_PANTRY_TOOL],   # skill 1: tools (today)
            output_format=ShoppingList,  # skill 2: structured output (last week)
            messages=messages,
        )
        print("stop_reason:", response.stop_reason)

        if response.stop_reason != "tool_use":
            break  # Claude is finished

        messages.append({"role": "assistant", "content": response.content})
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                found = check_pantry(block.input["items"])
                print("  pantry has:", found)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(found),
                })
        messages.append({"role": "user", "content": tool_results})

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
    print()
    print("Already at home:", ", ".join(shopping.already_have))


# This part only runs when you start the file directly (python brain.py),
# not when another file imports it (like app.py does).
if __name__ == "__main__":
    print_by_aisle(make_shopping_list("Tacos for 4 on Monday, pasta night for 2 on Wednesday."))
