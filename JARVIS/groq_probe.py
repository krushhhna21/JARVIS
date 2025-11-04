from dotenv import dotenv_values
from groq import Groq
import traceback

cfg = dotenv_values('.env')
api_key = cfg.get('GroqAPIKey')
if not api_key:
    print('No GroqAPIKey found in .env')
    raise SystemExit(1)

client = Groq(api_key=api_key)

# Short list of candidate model names to probe. Add or remove as needed.
candidate_models = [
    'llama3-7b',
    'llama3-13b',
    'groq-1',
    'groq-1-mini',
    'gpt-4o',
]

print('Probing Groq models (this makes very small requests):')
for m in candidate_models:
    try:
        print(f'\nTesting model: {m} ...', end=' ')
        resp = client.chat.completions.create(
            model=m,
            messages=[{'role': 'user', 'content': 'Hello'}],
            max_tokens=1,
            stream=False,
        )
        # If call succeeded, print a concise success line
        print('OK')
    except Exception as e:
        # Print the exception type and a short message
        short = repr(e)
        # try to detect 404/model-not-found in message
        lower = short.lower()
        if 'model_not_found' in lower or 'model not found' in lower or 'does not exist' in lower:
            print('MODEL_NOT_FOUND ->', short)
        else:
            print('ERROR ->', short)

print('\nProbe complete.')
