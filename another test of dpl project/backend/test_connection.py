from anthropic import Anthropic

client = Anthropic(
    api_key='sk-MxpahvsLXKvYGtvQwF37ede8dtLTccIDr0p3BZX76C3Xowzb',
    base_url="https://agentrouter.org",
)

message = client.messages.create(
    model="claude-opus-4-8",
    max_tokens=100,
    messages=[
        {"role": "user", "content": "Hello"}
    ]
)

print(message.content[0].text)