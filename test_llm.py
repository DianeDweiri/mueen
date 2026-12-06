from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq()

resp = client.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[{"role": "user", "content": "قل مرحبا بجملة وحدة"}],
)
print(resp.choices[0].message.content)