# firestore/seed.py
from google.cloud import firestore

# Initialize Firestore client
db = firestore.Client(project="nir0202")

# Tool definitions
tools = [
    {
        "name": "get_pet",
        "description": "Get a pet by ID",
        "parameters": {
            "type": "object",
            "properties": {
                "pet_id": {"type": "string", "description": "The ID of the pet"}
            },
            "required": ["pet_id"]
        },
        "output_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "name": {"type": "string"}
            }
        },
        "run_url": "https://pet-store-331801822151.us-central1.run.app/get_pet",
        "metadata": {"service": "pet-service"}
    },
    {
        "name": "list_pets",
        "description": "List all pets",
        "parameters": {
            "type": "object",
            "properties": {}
        },
        "output_schema": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "name": {"type": "string"}
                }
            }
        },
        "run_url": "https://pet-store-331801822151.us-central1.run.app/list_pets",
        "metadata": {"service": "pet-service"}
    },
    {
        "name": "search_pets",
        "description": "Search pets by keyword",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search keyword"}
            },
            "required": ["query"]
        },
        "output_schema": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "name": {"type": "string"}
                }
            }
        },
        "run_url": "https://pet-store-331801822151.us-central1.run.app/search_pets",
        "metadata": {"service": "search-service"}
    },
    {
        "name": "add_pet",
        "description": "Add a new pet to the store",
        "parameters": {
            "type": "object",
            "properties": {
                "pet_id": {"type": "string", "description": "Unique ID for the pet"},
                "pet_name": {"type": "string", "description": "Name of the pet"}
            },
            "required": ["pet_id", "pet_name"]
        },
        "output_schema": {
            "type": "object",
            "properties": {
                "status": {"type": "string"},
                "pet_id": {"type": "string"}
            }
        },
        "run_url": "https://pet-store-331801822151.us-central1.run.app/add_pet",
        "metadata": {"service": "pet-service"}
    },
    {
        "name": "delete_pet",
        "description": "Delete a pet by ID",
        "parameters": {
            "type": "object",
            "properties": {
                "pet_id": {"type": "string", "description": "The ID of the pet"}
            },
            "required": ["pet_id"]
        },
        "output_schema": {
            "type": "object",
            "properties": {
                "status": {"type": "string"},
                "pet_id": {"type": "string"}
            }
        },
        "run_url": "https://pet-store-331801822151.us-central1.run.app/delete_pet",
        "metadata": {"service": "pet-service"}
    }
]


# Seed Firestore
def seed():
    for tool in tools:
        db.collection("tool_registry").document(tool["name"]).set(tool)

if __name__ == "__main__":
    seed()
    print("Seeded Firestore with tool metadata.")
