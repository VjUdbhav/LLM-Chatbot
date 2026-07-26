import json
import math

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": (
                "Evaluate a mathematical expression and return the result. "
                "Use this whenever the user asks for a calculation, instead "
                "of computing it yourself, since it is exact and error-free."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": (
                            "A mathematical expression to evaluate, e.g. "
                            "'12 * (7 + 3)' or 'sqrt(144)'."
                        ),
                    }
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "word_counter",
            "description": (
                "Count the number of words and characters in a piece of text. "
                "Use this when the user asks how long a text is."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "The text to analyze.",
                    }
                },
                "required": ["text"],
            },
        },
    },
]


def calculator(expression: str) -> str:

    allowed_names = {
        name: getattr(math, name) for name in dir(math) if not name.startswith("_")
    }
    allowed_names.update({"abs": abs, "round": round})

    try:
        result = eval(expression, {"__builtins__": {}}, allowed_names)
        return json.dumps({"result": result})
    except Exception as e:
        return json.dumps({"error": f"Could not evaluate expression: {e}"})


def word_counter(text: str) -> str:
    words = len(text.split())
    characters = len(text)
    return json.dumps({"word_count": words, "character_count": characters})

TOOL_FUNCTIONS = {
    "calculator": calculator,
    "word_counter": word_counter,
}


def execute_tool_call(name: str, arguments_json: str) -> str:

    if name not in TOOL_FUNCTIONS:
        return json.dumps({"error": f"Unknown tool: {name}"})

    args = json.loads(arguments_json)
    return TOOL_FUNCTIONS[name](**args)
