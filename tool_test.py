import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()

check_pantry_tool = {
    "name": "check_pantry",
    "description": "Give it the ingredients you plan to buy, and it tells you which ones the user already has at home, so you can leave those off the list.",
    # 👉 YOU: one sentence: when should Claude use this, and what does it get back?
    "input_schema": {
        "type": "object",
        "properties": {
            "items": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["items"],
    },
}

response = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=2000,
    tools = [check_pantry_tool],
    # 👉 YOU: one line that gives Claude the menu of tools (hint: it's a list)
    messages=[{"role": "user", "content": "Tacos for 4. What do I need to buy?"}],
)

print("stop_reason:", response.stop_reason)
for block in response.content:
    print(block)