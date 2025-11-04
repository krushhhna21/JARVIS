from groq import Groq #Importing the Groq library to use its API.
import groq as _groq
from json import load, dump # Importing functions to read and write JSON files.
import datetime # Importing the datetime module for real-time date and time information.
from dotenv import dotenv_values # Importing dotenv_values to read environment variables from a .env file.
import json as _json
from Backend import Actions
import os as _os
from difflib import SequenceMatcher


def _log_chat(entry: str):
    try:
        _os.makedirs('Data', exist_ok=True)
        with open(_os.path.join('Data', 'chatbot.log'), 'a', encoding='utf-8') as lf:
            lf.write(f"[{datetime.datetime.now().isoformat()}] {entry}\n")
    except Exception:
        pass

#Load environment variables from the env file.
env_vars = dotenv_values(".env")

#Retrieve specific environment variables for username, assistant name, and API key.
Username = env_vars.get("Username")
Assistantname = env_vars.get("Assistantname")
GroqAPIKey = env_vars.get("GroqAPIKey")
GROQ_MODEL = env_vars.get("GROQ_MODEL")

# Initialize the Groq client if API usage is enabled.
USE_API = str(env_vars.get("USE_API", "True")).lower() in ("true", "1", "yes")
if USE_API and GroqAPIKey:
    client = Groq(api_key=GroqAPIKey)
else:
    client = None

#Initialize an empty list to store chat messages.
messages = []

#Define a system message that provides context to the Al chatbot about its role and behavior.
System = f"""Hello, I am {Username}, You are a very accurate and advanced AI named {Assistantname} which also has real-time up-to-date information from the internet and can provide answers to any question also you can perform various task.
*** You will answer the question from the provided data in a professional way and also you will answer in multilines not in a single line, there should be minimum 2 lines and if sentence is some big or on single line you will make it mutiline before answering ***
*** Answer in multi lines , i am saying multiline not ulti sentence  , there should be minimum 2 lines and can go more ***
*** Provide Answers In a sci-fi and a Professional Way, make sure to add full stops, commas, question marks, and use proper grammar also use advance english to impress the user.***
*** Do not tell time until I ask, just answer the question.***
*** Reply in only English, even if the question is in Hindi, reply in English.***
*** Do not provide notes in the output, just answer the question and never mention your training data. ***
*** You have a assistance and friendly nature and also you have some feeling and some favourable choices when user asks you something based on logic. You are also cherish in nature***
"""

# A list
SystemChatBot = [
    {"role":"system" , "content":System}
]


#Attempt to load the chat log from a JSON file.
try:
    with open(r"Data\ChatLog.json", "r") as f:
        messages = load(f) #Load existing messages from the chat log.
except FileNotFoundError:
    #If the file doesn't exist, create an empty JSON file to store chat logs.
    with open(r"Data\ChatLog.json", "w") as f:
        dump([], f)

#Function to get real-time date and time information.
def RealtimeInformation():
    current_date_time = datetime.datetime.now() # Get the current date and t
    day = current_date_time.strftime("A") # Day of the week.
    date = current_date_time.strftime("%d") # Day of the month.
    month = current_date_time.strftime("%B") # Full month name.
    year = current_date_time.strftime("%Y") # Year.
    hour = current_date_time.strftime("%H") # Hour in 24-hour format.
    minute = current_date_time.strftime("%M") # Minute.
    second = current_date_time.strftime("%S") # Second.
    #Format the information into a string.

    data = f"Please use this real-time information if needed, \n"
    data += f"Day: {day}\nDate: {date}\nMonth: {month}\nYear: {year}\n"
    data += f"Time: {hour} hours: {minute} minutes: {second} seconds.\n"
    return data

#Function to modify the chatbot's response for better formatting.
def AnswerModifier (Answer):
    lines = Answer.split('\n') # Split the response into lines.
    non_empty_lines = [line for line in lines if line.strip()]
    # Remove empty lines.
    modified_answer = '\n'.join(non_empty_lines) # Join the cleaned lines back together.
    return modified_answer
# Main chatbot function to handle user queries.
def ChatBot(Query):
    """ This function sends the user's query to the chatbot and returns the AI's response. """
    try:    
        # Trace incoming query for diagnostics
        try:
            _log_chat(f"Received Query: {Query}")
        except Exception:
            pass
        #Load the existing chat log from the JSON file.
        with open(r"Data\ChatLog.json", "r") as f:
            messages = load(f)

        messages.append({"role":"user" , "content":f"{Query}"})

        # Simple heuristic: if the user asked to 'open X', create a pending open_app action
        try:
            # Normalize query for mapping
            qnorm = (Query or "").strip()
            qlow = qnorm.lower()

            # Helper: fuzzy similarity ratio
            def _sim(a: str, b: str) -> float:
                return SequenceMatcher(None, a, b).ratio()

            # Candidate phrases for open-app mapping. Add more variants as needed.
            OPEN_CANDIDATES = [
                "open notepad",
                "open the notepad",
                "open notebook",
                "open note pad",
                "open notes",
                "open text editor",
                "open notepad.exe",
            ]

            # Try fuzzy-map the whole query to a known open command (lenient threshold)
            mapped_target = None
            for cand in OPEN_CANDIDATES:
                score = _sim(qlow, cand)
                if score >= 0.45:  # lenient match for noisy ASR
                    # prefer the canonical token after 'open '
                    mapped_target = cand.split('open ')[-1].strip()
                    try:
                        _log_chat(f"Fuzzy-mapped query '{Query}' -> '{mapped_target}' (score={score:.2f})")
                    except Exception:
                        pass
                    break

            # If mapped, write the pending open_app action
            if mapped_target:
                target = mapped_target.rstrip('.!?;,')
                action_obj = {"action": "open_app", "target": target}
                Actions.write_pending_action(action_obj)
                confirmation_msg = f"[ACTION REQUESTED] open_app -> {action_obj}. Please confirm in the GUI to execute."
                messages.append({"role": "assistant", "content": confirmation_msg})
                try:
                    _log_chat(f"Heuristic pending action written for query '{Query}': {action_obj}")
                except Exception:
                    pass
                with open(r"Data\ChatLog.json", "w") as f:
                    dump(messages, f, indent=4)
                return AnswerModifier(confirmation_msg)

            # Fallback: literal startswith 'open '
            if qlow.startswith("open "):
                target = qnorm[len("open "):].strip()
                if target:
                    # sanitize trailing punctuation (user may say 'open notepad.' with a period)
                    target = target.rstrip('.!?;,')
                    action_obj = {"action": "open_app", "target": target}
                    # write pending action and notify
                    Actions.write_pending_action(action_obj)
                    confirmation_msg = f"[ACTION REQUESTED] open_app -> {action_obj}. Please confirm in the GUI to execute."
                    messages.append({"role": "assistant", "content": confirmation_msg})
                    try:
                        _log_chat(f"Heuristic pending action written for query '{Query}': {action_obj}")
                    except Exception:
                        pass
                    with open(r"Data\ChatLog.json", "w") as f:
                        dump(messages, f, indent=4)
                    return AnswerModifier(confirmation_msg)
        except Exception:
            pass

        # Offline stub: if no Groq client is configured, return a canned response.
        if client is None:
            stub = f"[OFFLINE MODE] I can't call the Groq API. Here's a stub reply for: {Query}"
            messages.append({"role": "assistant", "content": stub})
            with open(r"Data\ChatLog.json", "w") as f:
                dump(messages, f, indent=4)
            return AnswerModifier(stub)

        # Make a request to the Groq API for a real response.
        model_name = GROQ_MODEL or 'llama3-7b'
        try:
            completion = client.chat.completions.create(
                model=model_name,
                messages= SystemChatBot + [{"role": "system", "content": RealtimeInformation()}]+ messages, # Include system information and chat history.
                max_tokens=1024,#Limit the maximum tokens in the response.
                temperature=0.7, #Adjust response randomness (higher means more random).
                top_p=1, #Use nucleus sampling to control diversity.
                stream=True, #Enable streaming response.
                stop=None #Allow the model to determine when to stop.
            )
        except _groq.NotFoundError as e:
            # Model not found or not accessible — write informative stub and return.
            err_msg = f"[GROQ MODEL ERROR] The model '{model_name}' was not found or inaccessible. Please set GROQ_MODEL in .env to a model you have access to.\nError: {e}"
            messages.append({"role": "assistant", "content": err_msg})
            with open(r"Data\ChatLog.json", "w") as f:
                dump(messages, f, indent=4)
            return AnswerModifier(err_msg)
        except Exception as e:
            # Other Groq/API errors — surface for debugging
            err_msg = f"[GROQ ERROR] {e}"
            messages.append({"role": "assistant", "content": err_msg})
            with open(r"Data\ChatLog.json", "w") as f:
                dump(messages, f, indent=4)
            return AnswerModifier(err_msg)

        Answer = ""   #Initialize an empty string to store the AI's response.

        #Process the streamed response chunks.
        for chunk in completion:
            if chunk.choices[0].delta.content:           # Check if there's content in the current chunk.
                Answer += chunk.choices[0].delta.content              # Append the content to the answer.

        Answer = Answer.replace("</s>", "")  #Clean up any unwanted tokens from the response.
        #Append the chatbot's response to the messages list.
        messages.append({"role": "assistant", "content": Answer})

        # Check whether the assistant included an ACTION: JSON block in its response.
        # Expected format (exact line): ACTION: {"action":"open_app","target":"notepad.exe"}
        try:
            for line in Answer.splitlines():
                if line.strip().startswith("ACTION:"):
                    raw = line.strip()[len("ACTION:"):].strip()
                    try:
                        # Log detection of ACTION block
                        try:
                            _log_chat(f"ACTION block detected: {raw}")
                        except Exception:
                            pass
                        action_obj = _json.loads(raw)
                        # Validate allowed actions
                        allowed = {"open_app", "run_command", "send_whatsapp", "send_email"}
                        if action_obj.get("action") in allowed:
                            # write the pending action for GUI confirmation
                            Actions.write_pending_action(action_obj)
                            try:
                                _log_chat(f"Pending action written by ChatBot: {action_obj}")
                            except Exception:
                                pass
                            # Also append a short assistant message prompting confirmation
                            confirmation_msg = f"[ACTION REQUESTED] {action_obj.get('action')} -> {action_obj}. Please confirm in the GUI to execute."
                            messages.append({"role": "assistant", "content": confirmation_msg})
                            Answer += "\n\n" + confirmation_msg
                    except Exception:
                        # ignore malformed ACTION blocks
                        pass
        except Exception:
            pass

        #Save the updated chat log to the JSON file.
        with open(r"Data\ChatLog.json", "w") as f:
            dump(messages, f, indent=4)

        #Return the formatted response.
        return AnswerModifier(Answer=Answer)
        
    except Exception as e:
        #Handle errors by printing the exception and resetting the chat log.
        print(f"Error: {e}")
        with open(r"Data\ChatLog.json", "w") as f:
            dump([], f, indent=4)
        return ChatBot(Query) #Retry the query after resetting the log.
    
if __name__ == "__main__":
    while True:
        user_input = input(f"{Username}: ") #Get user input.
        print(ChatBot(user_input))