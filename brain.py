from typing import Literal

import anthropic
from pydantic import BaseModel


class Item(BaseModel):
    name: str
    amount: float
    unit: str
    aisle: Literal["Produce", "Meat", "Dairy", "Bakery", "Pantry"]
    for_meals: list[str]


class ShoppingList(BaseModel):
    items: list[Item]


client = anthropic.Anthropic()

response = client.messages.parse(
    model="claude-opus-5-5",
    max_tokens=16000,
    system="You are a grocery planning assistant. Combine ingredients across all meals into one list. "
           "Put each item in a supermarket aisle: Produce, Meat, Dairy, Bakery, or Pantry. "
           "List each product only once. Put no notes in the unit.",
    messages=[
        {"role": "user", "content": "Tacos for 4 on Monday, pasta night for 2 on Wednesday."}
    ],
    output_format=ShoppingList,
)

shopping = response.parsed_output

aisles = {}
for item in shopping.items:
    aisles.setdefault(item.aisle, []).append(item)


for aisle, items in aisles.items():
    print()
    print(aisle.upper())
    for item in items:
        meals = ", ".join(item.for_meals)
        print(f"  [ ] {item.amount:g} {item.unit} {item.name}   ({meals})")
