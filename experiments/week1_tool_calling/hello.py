import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=(os.environ.get("LLM_API_KEY") or "").strip() or "ollama",
    base_url=(os.environ.get("LLM_BASE_URL") or "").strip() or "https://api.deepseek.com",
)
print([m.id for m in client.models.list().data])  # which models exist today

r = client.chat.completions.create(
    model=(os.environ.get("LLM_MODEL") or "").strip() or "deepseek-flash",
    messages=[{"role": "user", "content": "In one sentence: what is a PCAP file?"}],
)
print(r.choices[0].message.content)
print(r.usage)  # tokens used: note them for your report
