
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
try:
    # webdriver_manager is optional at import time; initialization will be lazy
    from webdriver_manager.chrome import ChromeDriverManager
except Exception:
    ChromeDriverManager = None
from dotenv import dotenv_values
import os
import mtranslate as mt
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import WebDriverException
import datetime
import queue

# Load environment variables from the .env file.
env_vars = dotenv_values(".env")
# Get the input language setting from the environment variables, default to "en" if not set.
InputLanguage = env_vars.get("InputLanguage", "en")
USE_API = str(env_vars.get("USE_API", "True")).lower() in ("true", "1", "yes")
USE_FAKE_SPEECH = str(env_vars.get("USE_FAKE_SPEECH", "False")).lower() in ("true", "1", "yes")
USE_VOSK = str(env_vars.get("USE_VOSK", "False")).lower() in ("true", "1", "yes")
VOSK_MODEL_PATH = env_vars.get("VOSK_MODEL_PATH", "models/vosk-model-small-en-us-0.15")
USE_COMMAND_GRAMMAR = str(env_vars.get("USE_COMMAND_GRAMMAR", "False")).lower() in ("true", "1", "yes")
# Commands that we will listen for in grammar mode. Keep short phrases for reliability.
COMMAND_PHRASES = []
_phrases_raw = env_vars.get("COMMAND_PHRASES", "open notepad|open calculator|open explorer")
if _phrases_raw:
    COMMAND_PHRASES = [p.strip() for p in _phrases_raw.split("|") if p.strip()]

# Debugging print to check if InputLanguage is loaded correctly.
print(f"Input Language: {InputLanguage}")

# Define the HTML code for the speech recognition interface.
HtmlCode = '''<!DOCTYPE html>
<html lang="en">
<head>
    <title>Speech Recognition</title>
</head>
<body>
    <button id="start" onclick="startRecognition()">Start Recognition</button>
    <button id="end" onclick="stopRecognition()">Stop Recognition</button>
    <p id="output"></p>
    <script>
        const output = document.getElementById('output');
        let recognition;

        function startRecognition() {
            recognition = new webkitSpeechRecognition() || new SpeechRecognition();
            recognition.lang = '';
            recognition.continuous = true;

            recognition.onresult = function(event) {
                const transcript = event.results[event.results.length - 1][0].transcript;
                output.textContent += transcript;
            };

            recognition.onend = function() {
                recognition.start();
            };
            recognition.start();
        }

        function stopRecognition() {
            recognition.stop();
            output.innerHTML = "";
        }
    </script>
</body>
</html>'''

# Replace the language setting in the HTML code with the input language from the environment variables.
HtmlCode = str(HtmlCode).replace("recognition.lang = '';", f"recognition.lang = '{InputLanguage}';")

# Write the modified HTML code to a file.
with open(r"DataVoice.html", "w") as f:
    f.write(HtmlCode)

# Get the current working directory.
current_dir = os.getcwd()

# Generate the absolute file path for the HTML file.
Link = f"file:///{os.path.abspath('DataVoice.html')}"
print(f"Attempting to open file at: {Link}")  # Debugging print statement

# Set Chrome options for the WebDriver.
chrome_options = Options()
user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/89.0.142.86 Safari"
chrome_options.add_argument(f'user-agent={user_agent}')
chrome_options.add_argument("--use-fake-ui-for-media-stream")
chrome_options.add_argument("--use-fake-device-for-media-stream")
chrome_options.add_argument("--headless")  # Headless mode (runs in the background without opening a browser window)
chrome_options.add_argument("--disable-gpu")  # To ensure smoother operation in headless mode
chrome_options.add_argument("--window-size=1920x1080")  # Optional: Set window size to avoid issues with page elements

# We'll initialize the Chrome WebDriver lazily inside SpeechRecognition()
# to avoid network/download attempts at module import time. This allows the
# application and GUI to run in environments without outbound network.
_driver = None
_driver_init_attempted = False


def _log(msg: str):
    try:
        os.makedirs(os.path.join(os.getcwd(), 'Data'), exist_ok=True)
        with open(os.path.join('Data', 'speech.log'), 'a', encoding='utf-8') as f:
            f.write(f"[{datetime.datetime.now().isoformat()}] {msg}\n")
    except Exception:
        # best-effort logging only
        pass

def _ensure_driver():
    """Attempt to create and return a webdriver.Chrome instance.
    Returns the driver or None if initialization failed.
    """
    global _driver, _driver_init_attempted
    if _driver is not None:
        return _driver

    if _driver_init_attempted:
        return None

    _driver_init_attempted = True

    try:
        # If the user disabled API/network usage, don't attempt any driver download.
        if not USE_API:
            return None

        # If webdriver_manager is available, try to download/locate chromedriver.
        if ChromeDriverManager is not None:
            service = Service(ChromeDriverManager().install())
        else:
            # No webdriver manager available; caller can set a local chromedriver path
            # by environment variable CHROMEDRIVER_PATH if desired.
            chromedriver_path = os.getenv('CHROMEDRIVER_PATH')
            if chromedriver_path:
                service = Service(chromedriver_path)
            else:
                return None

        _driver = webdriver.Chrome(service=service, options=chrome_options)
        return _driver
    except Exception:
        # Could not create the driver (network blocked, incompatible versions, etc.)
        _driver = None
        return None

# Define the path for temporary files.
TempDirPath = rf"{current_dir}/Frontend/Files"

# Function to set the assistant's status by writing it to a file.
def SetAssistantStatus(Status):
    with open(rf"{TempDirPath}/Status.data", "w", encoding="utf-8") as file:
        file.write(Status)

# Function to modify a query to ensure proper punctuation and formatting.
def QueryModifier(Query):
    new_query = Query.lower().strip()
    query_words = new_query.split()
    question_words = ["how", "what", "who", "where", "when", "why", "which", "whose", "whom", "can you", "what's", "wh"]

    # Check if the query is a question and add a question mark if necessary.
    if any(word + " " in new_query for word in question_words):
        if query_words[-1][-1] in ['.', '?', '!']:
            new_query = new_query[:-1] + '?'
        else:
            new_query += '?'
    else:
        # Add a period if the query is not a question.
        if query_words[-1][-1] in ['.', '?', '!']:
            new_query = new_query[:-1] + '.'
        else:
            new_query += '.'
    return new_query

# Function to translate text into English using the mtranslate library.
def UniversalTranslator(Text):
    english_translation = mt.translate(Text, "en", "auto")
    return english_translation.capitalize()

# Function to perform speech recognition using the WebDriver.
def SpeechRecognition():
    global _driver
    # If VOSK local STT is enabled, try to use microphone + vosk
    if USE_VOSK:
        try:
            # lazy imports
            from vosk import Model, KaldiRecognizer
            import sounddevice as sd
            import json as _json

            model_path = VOSK_MODEL_PATH
            if not os.path.exists(model_path):
                _log(f"VOSK model not found at {model_path}. Please download and set VOSK_MODEL_PATH in .env")
            else:
                try:
                    model = Model(model_path)
                    # If command grammar mode is enabled and we have phrases, initialize recognizer with grammar
                    if USE_COMMAND_GRAMMAR and COMMAND_PHRASES:
                        # Build a simple JSON grammar for VOSK (list of phrases)
                        try:
                            grammar_json = _json.dumps(COMMAND_PHRASES)
                            rec = KaldiRecognizer(model, 16000, grammar_json)
                            _log(f"VOSK KaldiRecognizer initialized with grammar phrases: {COMMAND_PHRASES}")
                        except Exception as e:
                            _log(f"VOSK grammar init failed, falling back to freeform ASR: {e}")
                            rec = KaldiRecognizer(model, 16000)
                    else:
                        rec = KaldiRecognizer(model, 16000)
                    q = queue.Queue()

                    def callback(indata, frames, time, status):
                        if status:
                            _log(f"sounddevice status: {status}")
                        q.put(bytes(indata))

                    # Record for up to 6 seconds or until recognizer returns a final result
                    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype='int16', channels=1, callback=callback):
                        start = datetime.datetime.now()
                        # If grammar mode is on, listen shorter (2s) for quick command detection
                        max_seconds = 2 if (USE_COMMAND_GRAMMAR and COMMAND_PHRASES) else 6
                        while (datetime.datetime.now() - start).total_seconds() < max_seconds:
                            try:
                                data = q.get(timeout=1)
                            except Exception:
                                continue
                            if rec.AcceptWaveform(data):
                                res = rec.Result()
                                try:
                                    txt = _json.loads(res).get('text', '')
                                except Exception:
                                    txt = ''
                                _log(f"VOSK recognized: {txt}")
                                # If grammar mode, and we recognized a phrase, return immediately
                                if (USE_COMMAND_GRAMMAR and COMMAND_PHRASES and txt.strip()):
                                    return txt
                                # Otherwise, in freeform mode return any final text
                                if not USE_COMMAND_GRAMMAR:
                                    return txt
                            else:
                                # partial = rec.PartialResult()
                                pass
                        # If grammar mode and nothing matched in short window, fall back to longer freeform listen
                        if USE_COMMAND_GRAMMAR and COMMAND_PHRASES:
                            start2 = datetime.datetime.now()
                            while (datetime.datetime.now() - start2).total_seconds() < 4:
                                try:
                                    data = q.get(timeout=1)
                                except Exception:
                                    continue
                                if rec.AcceptWaveform(data):
                                    res = rec.Result()
                                    try:
                                        txt = _json.loads(res).get('text', '')
                                    except Exception:
                                        txt = ''
                                    _log(f"VOSK recognized (fallback): {txt}")
                                    return txt
                except Exception as e:
                    _log(f"VOSK runtime error: {e}")
        except Exception as e:
            _log(f"VOSK imports failed or not installed: {e}")
        # If VOSK failed, fall through to other methods
    # Ensure we have a driver; if not available, degrade gracefully.
    # If fake-speech mode is enabled, read the test input file and return it.
    if USE_FAKE_SPEECH:
        test_path = os.path.join(os.getcwd(), 'Frontend', 'Files', 'SpeechTest.input')
        if os.path.exists(test_path):
            try:
                with open(test_path, 'r', encoding='utf-8') as f:
                    return f.read().strip()
            except Exception:
                return ""
        return ""
    driver = _ensure_driver()
    if driver is None:
        # No webdriver available (likely offline). For testing, read a test file if present,
        # otherwise return an empty string so the main loop can continue.
        test_path = os.path.join(os.getcwd(), 'Frontend', 'Files', 'SpeechTest.input')
        if os.path.exists(test_path):
            with open(test_path, 'r', encoding='utf-8') as f:
                text = f.read().strip()
            return text
        return ""

    # Open the HTML file in the browser.
    try:
        driver.get(Link)

        # Wait until the 'start' button is available, then click it to start speech recognition.
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "start"))).click()

        # Poll for text but keep the loop bounded so failures bubble up as handled exceptions.
        for _ in range(600):  # up to ~60s (with small sleep); prevents infinite busy-loop
            try:
                Text = driver.find_element(by=By.ID, value="output").text
                if Text:
                    # Stop recognition by clicking the stop button.
                    try:
                        driver.find_element(by=By.ID, value="end").click()
                    except Exception:
                        pass
                    return Text
            except Exception:
                # element not ready yet, short sleep and continue
                from time import sleep
                sleep(0.1)
                continue
        # timed out waiting for text; return empty so the caller may continue
        _log("SpeechRecognition: timed out waiting for transcript")
        return ""
    except WebDriverException as e:
        # log and clean up the driver, then return empty so FirstThread doesn't crash
        try:
            _log(f"WebDriverException in SpeechRecognition: {e}")
        except Exception:
            pass
        try:
            driver.quit()
        except Exception:
            pass
        # reset global driver so future attempts may re-initialize
        try:
            _driver = None
        except Exception:
            pass
        return ""
    except Exception as e:
        # Catch-all: log and return empty string instead of letting exceptions escape
        try:
            _log(f"Unexpected exception in SpeechRecognition: {e}")
        except Exception:
            pass
        try:
            driver.quit()
        except Exception:
            pass
        try:
            _driver = None
        except Exception:
            pass
        return ""

# Main execution block.
if __name__ == "__main__":
    while True:
        try:
            # Continually perform speech recognition and print the recognized text.
            Text = SpeechRecognition()
            if InputLanguage.lower() == "en" or "en" in InputLanguage.lower():
                print(QueryModifier(Text))
            else:
                SetAssistantStatus('Translating ...')
                print(QueryModifier(UniversalTranslator(Text)))
        except Exception as e:
            print(f"An error occurred: {e}")
            break