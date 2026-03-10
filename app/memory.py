import json
import os

class Memory:
    def __init__(self, filepath="memory.json"):
        self.filepath = filepath
        self.storage = self.load_memory()

    def load_memory(self):
        if os.path.exists(self.filepath):
            with open(self.filepath, "r") as f:
                return json.load(f)
        return {}

    def store(self, query, result):
        self.storage[query] = result
        with open(self.filepath, "w") as f:
            json.dump(self.storage, f)

    def retrieve(self, query):
        return self.storage.get(query, "No memory found.")