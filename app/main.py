from agent import Agent
from tools import search_tool
from memory import Memory


if __name__ == "__main__":
    tools = {
    "search": search_tool
}

    memory = Memory()
    agent = Agent(tools, memory)

    print("AI Agent Started. Type 'exit' to quit.\n")

    while True:
        query = input("Enter your query: ")

        if query.lower() == "exit":
            print("Exiting agent...")
            break

        response = agent.run(query)

        print("Agent Response:")
        print(response)
        print()