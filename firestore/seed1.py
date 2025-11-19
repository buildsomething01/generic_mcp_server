

# firestore/seed.py
from google.cloud import firestore

# Initialize Firestore client
db = firestore.Client(project="nir0202")

# Tool definitions
tools = [
    {
    "name": "get_employee_information",
    "description": "Read employee information using a filter . Useful for fetching employees keyed by a field like personId.",
    "parameters": {
        "type": "object",
        "properties": {
            "where": {
                "type": "object",
                "description": "Filter for multi_read",
                "properties": {
                    "employees": {
                        "type": "object",
                        "properties": {
                            "key": {
                                "type": "string",
                                "description": "Lookup key field (e.g., 'personid')"
                            },
                            "values": {
                                "type": "array",
                                "items": { "type": ["string", "number"] },
                                "description": "Optional list of key values to fetch"
                            }
                        },
                        "required": ["key"]
                    }
                },
                "required": ["employees"]
            }
        },
        "required": ["where"]
    },
    "output_schema": {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "displayName": { "type": "string" },
                "name":        { "type": "string" },
                "personId":    { "type": "integer" },
                "fullName":    { "type": "string" },
                "personNumber":{ "type": "string" }
            }
        }
    },
    "run_url": "https://pet-store-331801822151.us-central1.run.app/api/v1/commons/persons/base_persons/multi_read",
    "metadata": { "service": "commons-persons" }
}

]

# Seed Firestore
def seed():
    for tool in tools:
        db.collection("tool_registry").document(tool["name"]).set(tool)

if __name__ == "__main__":
    seed()
    print("Seeded Firestore with tool metadata.")
