from dotenv import dotenv_values
from groq import Groq
import traceback

cfg = dotenv_values(".env")
key = cfg.get("GroqAPIKey")
print("Groq key present:", bool(key))
# Do NOT print the key here. We only show presence/format info.
try:
    client = Groq(api_key=key)
    # Small non-streaming chat request (model may vary by account)
    resp = client.chat.completions.create(
        model='llama3-7b',
        messages=[{'role':'user','content':'Hello, please reply briefly.'}],
        max_tokens=32,
        stream=False
    )
    print("Groq call OK — type:", type(resp))
    # Try a concise preview if possible
    if hasattr(resp, 'choices'):
        print("Preview (first choice):", resp.choices[0] if resp.choices else resp)
    else:
        print("Response repr:", repr(resp))
except Exception:
    traceback.print_exc()
