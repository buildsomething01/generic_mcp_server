def load_tools():
    return [
        {
            "name": "add_pet",
            "description": "Add a new pet to the store",
            "parameters": {
                "type": "object",
                "required": ["pet_id", "pet_name"],
                "properties": {
                    "pet_id": {"type": "string", "description": "Unique ID for the pet"},
                    "pet_name": {"type": "string", "description": "Name of the pet"}
                }
            },
            "run_url": "https://petstore.example.com/add"
        },
        {
            "name": "list_pets",
            "description": "List all pets",
            "parameters": {
                "type": "object",
                "properties": {}
            },
            "run_url": "https://petstore.example.com/list"
        }
    ]

def load_prompts():
    return [
        {
            "name": "summarize_petstore",
            "description": "Summarize the petstore database",
            "parameters": {
                "type": "object",
                "properties": {
                    "detail_level": {"type": "string", "enum": ["short", "long"]}
                }
            }
        }
    ]

def load_resources():
    return [
        {
            "name": "pet_schema_doc",
            "description": "Petstore OpenAPI schema",
            "metadata": {
                "url": "https://petstore.example.com/schema.yaml",
                "format": "OpenAPI"
            }
        }
    ]
