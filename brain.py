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


# Design B: the tool just hands over the whole pantry. Claude decides what matches.
LIST_PANTRY_TOOL = {
    "name": "list_pantry",
    "description": "Use this before building a shopping list. Returns everything the user already has at home. Leave off the list anything they already have, including close variants and synonyms (e.g. red onion counts as onion, coriander as cilantro).",
    "input_schema": {"type": "object", "properties": {}},  # no inputs needed
}


def list_pantry() -> list[str]:
    """Design B's real function: no matching at all, just the raw pantry."""
    with open("pantry.json") as f:
        return json.load(f)["have"]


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


# Running total of what every Claude call has cost (eval.py reads and resets it).
COST = {"total": 0.0}


def make_shopping_list(meals: str, design: str = "check") -> ShoppingList:
    """The agent loop: Claude checks the pantry, then returns a checked ShoppingList.

    design="check": code does the matching (check_pantry).
    design="list":  Claude does the matching (list_pantry).
    """
    messages = [{"role": "user", "content": meals}]
    tools = [CHECK_PANTRY_TOOL] if design == "check" else [LIST_PANTRY_TOOL]

    while True:
        response = client.messages.parse(
            model="claude-opus-5-5",
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            tools=tools,                 # skill 1: tools (today)
            output_format=ShoppingList,  # skill 2: structured output (last week)
            messages=messages,
        )
        print("stop_reason:", response.stop_reason)

        # What this one call cost. Opus 5.5: $4 per million input tokens, $20 per million output.
        u = response.usage
        cost = u.input_tokens * 4 / 1_000_000 + u.output_tokens * 20 / 1_000_000
        COST["total"] += cost
        print(f"  tokens in={u.input_tokens} out={u.output_tokens}  cost=${cost:.4f}")

        if response.stop_reason != "tool_use":
            break  # Claude is finished

        messages.append({"role": "assistant", "content": response.content})
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                # Run whichever tool Claude asked for, by its name.
                if block.name == "check_pantry":
                    found = check_pantry(block.input["items"])
                else:
                    found = list_pantry()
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
