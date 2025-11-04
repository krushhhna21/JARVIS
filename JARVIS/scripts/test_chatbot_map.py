import sys
sys.path.insert(0, r'e:\JARVIS\JARVIS')
from Backend import Chatbot
print('Calling ChatBot...')
res = Chatbot.ChatBot("look it's")
print('Result:\n', res)
