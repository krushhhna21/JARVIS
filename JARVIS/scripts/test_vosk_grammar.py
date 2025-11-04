import sys
sys.path.insert(0, r'e:\JARVIS\JARVIS')
from Backend import SpeechToText
print('USE_VOSK =', SpeechToText.USE_VOSK)
print('USE_COMMAND_GRAMMAR =', SpeechToText.USE_COMMAND_GRAMMAR)
print('COMMAND_PHRASES =', SpeechToText.COMMAND_PHRASES)
# Try to initialize the model and KaldiRecognizer with grammar if enabled
if SpeechToText.USE_VOSK:
    from vosk import Model, KaldiRecognizer
    import json
    m = Model(SpeechToText.VOSK_MODEL_PATH)
    if SpeechToText.USE_COMMAND_GRAMMAR and SpeechToText.COMMAND_PHRASES:
        print('Initializing recognizer with grammar...')
        rec = KaldiRecognizer(m, 16000, json.dumps(SpeechToText.COMMAND_PHRASES))
        print('Grammar recognizer initialized OK')
    else:
        print('Initializing recognizer in freeform mode...')
        rec = KaldiRecognizer(m, 16000)
        print('Freeform recognizer initialized OK')
else:
    print('VOSK not enabled in env')
