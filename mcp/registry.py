from google.cloud import firestore

def load_tools():
    db = firestore.Client()
    docs = db.collection("tool_registry").stream()
    tools = []
    for doc in docs:
        tool_data = doc.to_dict()
        tools.append(tool_data)
    return tools