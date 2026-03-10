import requests
import urllib.parse

class Tool:
    def __init__(self, name, function, description=""):
        self.name = name
        self.function = function
        self.description = description

    def run(self, query):
        return self.function(query)


def search_function(query):
    topic = query.replace("search", "").strip()

    if not topic:
        return "Please provide a topic to search."

    encoded_topic = urllib.parse.quote(topic)

    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded_topic}"

    headers = {
        "User-Agent": "AI-Agent-System/1.0"
    }

    response = requests.get(url, headers=headers)

    if response.status_code != 200:
        return f"No information found. Status code: {response.status_code}"

    data = response.json()

    return data.get("extract", "No summary available.")


search_tool = Tool(
    name="search",
    function=search_function,
    description="Search information from Wikipedia"
)