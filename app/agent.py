class Agent:
    def __init__(self, tools, memory):
        self.tools = tools
        self.memory = memory

    
    def decide_tool(self, query):
        q = query.lower().strip()

        if q.startswith("search"):
            return "search"

        if q.startswith("memory") or q.startswith("remember"):
            return "memory"

        return None

    def run(self, query):
        tool_name = self.decide_tool(query)

        if tool_name in self.tools:
            print(f"Agent Plan: I will use {tool_name} tool")

            tool = self.tools[tool_name]

            result = tool.run(query)

            self.memory.store(query, result)

            return result

        elif tool_name == "memory":
            print("Agent Plan: I will retrieve stored information")

            parts = query.split(maxsplit=1)

            if len(parts) == 2:
                topic = parts[1]
                return self.memory.retrieve(f"search {topic}")

            return "Please specify memory topic."

        return "No suitable tool found."