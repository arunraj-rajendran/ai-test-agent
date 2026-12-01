import ollama
import json
import re

MODEL_CONTROL_TOKENS = re.compile(
    r"</?think>|/no_think|/think|<\|im_start\|>|<\|im_end\|>",
    re.IGNORECASE
)

def load_system_prompt():

    with open("prompts/system_prompt.txt", "r") as file:
        return file.read()

def load_healing_prompt():

    with open("prompts/healing_prompt.txt", "r") as file:
        return file.read()

def create_execution_plan(user_prompt):

    system_prompt = load_system_prompt()

    # Split the user prompt into chunks of 20 lines
    lines = user_prompt.splitlines()
    chunks = [lines[i:i + 20] for i in range(0, len(lines), 20)]

    if not chunks:
        chunks = [[]]

    # Final execution plan
    execution_plan = {
        "steps": []
    }

    for chunk_number, chunk_lines in enumerate(chunks, start=1):

        chunk_prompt = "\n".join(chunk_lines)

        response = ollama.chat(

            model='qwen3:8b',  # mistral

            messages=[
                {
                    'role': 'system',
                    'content': system_prompt
                },
                {
                    'role': 'user',
                    'content': chunk_prompt
                }
            ],
            options={
                'temperature': 0
            },
            think=False
        )

        content = response['message']['content']

        print(
            f"\nAI RESPONSE - CHUNK "
            f"{chunk_number}/{len(chunks)}:\n"
        )
        print(content)

        parsed = extract_json(content)

        # -------------------------------------------------
        # Normalize AI response
        # -------------------------------------------------
        # Expected:
        # {
        #     "steps": [...]
        # }
        #
        # But sometimes AI returns:
        # [
        #     {...},
        #     {...}
        # ]
        #
        # Convert the array into the expected structure.
        if isinstance(parsed, list):
            parsed = {
                "steps": parsed
            }

        # -------------------------------------------------
        # Validate normalized response
        # -------------------------------------------------
        if not isinstance(parsed, dict):
            raise ValueError(
                f"Planner response for chunk {chunk_number} "
                f"must be a JSON object"
            )

        if "steps" not in parsed:
            raise ValueError(
                f"Planner response for chunk {chunk_number} "
                f"does not contain 'steps'"
            )

        if not isinstance(parsed["steps"], list):
            raise ValueError(
                f"'steps' in chunk {chunk_number} "
                f"must be a JSON array"
            )

        # Append this chunk's steps to the final plan
        execution_plan["steps"].extend(parsed["steps"])

    print("\nCOMBINED EXECUTION PLAN:\n")
    print(json.dumps(execution_plan, indent=2))

    return sanitize_model_output(execution_plan)

def sanitize_model_output(value):
    if isinstance(value, str):
        return MODEL_CONTROL_TOKENS.sub("", value).strip()

    if isinstance(value, list):
        return [sanitize_model_output(item) for item in value]

    if isinstance(value, dict):
        return {
            sanitize_model_output(key): sanitize_model_output(val)
            for key, val in value.items()
        }

    return value

def get_locators(elements,step_name,agent_prompt):
    candidate_data = [
        {
            "tag": c["element"].get("tag"),
            "text": c["element"].get("text"),
            "label": c["element"].get("label"),
            "id": c["element"].get("id"),
            "arialabel":c["element"].get("ariaLabel"),
            "role":c["element"].get("role"),
            "placeholder":c["element"].get("placeholder"),
            "name":c["element"].get("name"),
            "value":c["element"].get("value"),
            "class": c["element"].get("class"),
            "final_score": c["final_score"]
        }
        for c in elements
    ]

    payload = {
        "scenario": agent_prompt,
        "step": step_name,
        "candidates": candidate_data
    }

    system_prompt = load_healing_prompt()
    response = ollama.chat(
        model='mistral',
        messages=[
            {
                'role': 'system',
                'content':system_prompt
            },
            {
                'role': 'user',
                'content': json.dumps(payload, indent=2)
            }
        ]
    )

    content = response['message']['content']

    print("\nAI RESPONSE:\n")
    print(content)

    parsed = extract_json(content)

    return parsed

def extract_json(text):

    text = text.strip()

    # First try parsing the complete response directly
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # If the model added markdown or explanatory text,
    # locate the first complete JSON object or array.
    decoder = json.JSONDecoder()

    for index, character in enumerate(text):

        if character not in '[{':
            continue

        try:
            value, _ = decoder.raw_decode(text[index:])
            return value

        except json.JSONDecodeError:
            continue

    raise ValueError("No valid JSON found in LLM output")