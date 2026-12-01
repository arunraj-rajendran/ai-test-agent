import ollama

response = ollama.chat(
    model='mistral',
    messages=[
        {
            'role': 'user',
            'content': 'Say hello like a testing AI agent'
        }
    ]
)

print(response['message']['content'])