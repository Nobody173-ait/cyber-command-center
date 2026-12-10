PLUGIN_META = {
    "id": "my_scanner",
    "name": "My Scanner",
    "category": "custom",
    "version": "1.0.0",
    "description": "Custom Lego plugin",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "TARGET", "placeholder": "example.com", "help": "เป้าหมาย"}
    ],
}


def run(params: dict) -> dict:
    target = params["target"]
    return {"target": target, "message": "Hello from my_scanner!"}
