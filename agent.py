import json
import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()

check_pantry_tool = {
    "name": "check_pantry",
    "description": "Use this before building a shopping list. Give it the ingredients you plan to buy, and it tells you which ones the user already has at home, so you can leave those off the list.",
    "input_schema": {
        "type": "object",
        "properties": {"items": {"type": "array", "items": {"type": "string"}}},
        "required": ["items"],
    },
}


def check_pantry(items):
    """The REAL function. Claude never sees this code, only the description above."""
    with open("pantry.json") as f:
        have = json.load(f)["have"]
    return [item for item in items if item.lower() in have]


messages = [{"role": "user", "content": "Tacos for 4. What do I need to buy?"}]

while True:
    response = client.messages.create(
        model="claude-opus-5-5",
        max_tokens=4000,
        tools=[check_pantry_tool],
        messages=messages,
    )
    print("stop_reason:", response.stop_reason)

    if response.stop_reason=="end_turn":  # 👉 YOU: when is Claude finished? (compare response.stop_reason to something)
        break

    # Save Claude's turn (including its tool request) into the conversation.
    messages.append({"role": "assistant", "content": response.content})

    tool_results = []
    for block in response.content:
        if block.type == "tool_use":
            found = check_pantry(block.input["items"])
            print("  Claude asked about:", block.input["items"])
            print("  Pantry has:", found)
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,  # 👉 YOU: the ticket number from the tool_use block
                "content": json.dumps(found),
            })

    # Send the answers back as the next "user" turn.
    messages.append({"role": "user", "content": tool_results})

# Claude is finished: print its final answer.
for block in response.content:
    if block.type == "text":
        print(block.text)
