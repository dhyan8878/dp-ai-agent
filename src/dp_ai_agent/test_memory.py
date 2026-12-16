
from dp_ai_agent.memory_store import memory

# Add a conversation to memory
messages = [
    {
        "role": "user",
        "content": "My name is Dhyanesh. I am a Python developer."
    },
    {
        "role": "assistant",
        "content": "Nice to meet you, Dhyanesh!"
    },
    {
        "role": "user",
        "content": "I am currently learning Agentic AI and LangGraph."
    }
]

result = memory.add(
    messages,
    user_id="dhyanesh",
)

print("\nAdded memories:")
print(result)

# Search previously stored information
search_result = memory.search(
    "What is Dhyanesh learning?",
    filters={"user_id": "dhyanesh"},
)

print("\nRetrieved memories:")
print(search_result)
