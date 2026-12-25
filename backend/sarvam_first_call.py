import os

from sarvamai import SarvamAI

client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])
response = client.chat.completions_v2(
    model="deepseekv4.1-flash-1214",
    messages=[{"role": "user", "content": "Reply with a short greeting."}],
    max_tokens=200,
)

print(response.choices[0].message.content)
