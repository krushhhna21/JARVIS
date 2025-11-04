from dotenv import dotenv_values
from groq import Groq
import traceback

cfg = dotenv_values('.env')
api_key = cfg.get('GroqAPIKey')
model = cfg.get('GROQ_MODEL')
if not api_key:
    print('No GroqAPIKey found in .env')
    raise SystemExit(1)

print('Probing single model:', model)
client = Groq(api_key=api_key)
try:
    resp = client.chat.completions.create(
        model=model,
        messages=[{'role': 'user', 'content': 'Hello'}],
        max_tokens=1,
        stream=False,
    )
    print('Call OK')
    print(getattr(resp,'choices', resp))
except Exception as e:
    print('Groq test error:', repr(e))
    traceback.print_exc()
