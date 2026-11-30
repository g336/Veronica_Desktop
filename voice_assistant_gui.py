import customtkinter as ctk
import speech_recognition as sr
import datetime
import webbrowser
import threading
import pvporcupine
import pyaudio
import struct
import time
import os
import random
import requests
import pyautogui
import re
import wikipedia
from dotenv import load_dotenv

# --- AI & VOICE ENGINE IMPORTS ---
import asyncio
import edge_tts
import tempfile
import pygame
from faster_whisper import WhisperModel
import ollama

# ---------------- SECURITY & ENV ----------------
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_path)
PICOVOICE_ACCESS_KEY = os.getenv("PICOVOICE_KEY")

WAKE_KEYWORD = "jarvis"
listening_active = False

porcupine = None
pa = None
audio_stream = None

# ---------------- AUDIO & WHISPER SETUP ----------------
pygame.mixer.init()

print("Initializing Whisper offline STT model...")
whisper_model = WhisperModel("base", device="cpu", compute_type="int8")
print("Whisper ready!")

# ---------------- UI THEME SETTINGS ----------------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG_COLOR = "#0F172A"       
CHAT_BG = "#1E293B"        
FG_COLOR = "#F8FAFC"       
ACCENT_COLOR = "#00E5FF"   
BTN_START = "#10B981"      
BTN_START_HOVER = "#059669"
BTN_STOP = "#EF4444"       
BTN_STOP_HOVER = "#DC2626"

# ---------------- TOOL FUNCTIONS ----------------
def open_url(url, name):
    webbrowser.open(url)
    return f"Opening {name}"

def get_weather():
    try:
        res = requests.get("https://ipinfo.io/json").json()
        city = res.get("city", "")
        weather_res = requests.get(f"https://wttr.in/{city}?format=%t+and+%C")
        if weather_res.status_code == 200:
            return f"The current weather in {city} is {weather_res.text.strip()}."
        else:
            return "I couldn't fetch the weather right now."
    except Exception:
        return "I couldn't connect to the weather service right now."

def get_location():
    try:
        res = requests.get("https://ipinfo.io/json").json()
        city = res.get("city", "your city")
        region = res.get("region", "your region")
        return f"You are currently in or near {city}, {region}."
    except Exception:
        return "I couldn't determine your location."

def open_alarm():
    os.system("start ms-clock:")
    return "Opening your Windows alarms."

def solve_math(command):
    cmd = command.lower()
    cmd = cmd.replace("what is", "").replace("calculate", "").replace("math", "").strip()
    cmd = cmd.replace("plus", "+").replace("minus", "-").replace("times", "*").replace("multiplied by", "*").replace("divided by", "/").replace("over", "/")
    expression = re.sub(r'[^0-9\+\-\*\/\.]', '', cmd)
    if not expression:
        return "I didn't catch the numbers."
    try:
        answer = eval(expression)
        return f"The answer is {answer}."
    except Exception:
        return "I had trouble calculating that."

def search_wikipedia(command):
    search_term = command.replace("search for", "").replace("look up", "").replace("who is", "").replace("tell me about", "").replace("search", "").strip()
    if not search_term:
        return "What would you like me to look up?"
    try:
        result = wikipedia.summary(search_term, sentences=2)
        return result
    except wikipedia.exceptions.DisambiguationError:
        return f"There are many results for {search_term}. Please be more specific."
    except wikipedia.exceptions.PageError:
        return f"I couldn't find information on {search_term}."
    except Exception:
        return "I encountered an error while searching."

def change_volume(action):
    if action == "up":
        pyautogui.press('volumeup', presses=6)
        return "Turning volume up."
    elif action == "down":
        pyautogui.press('volumedown', presses=6)
        return "Turning volume down."
    elif action == "mute":
        pyautogui.press('volumemute')
        return "Muting volume."

def control_media(action):
    pyautogui.press('playpause')
    return f"{action.capitalize()}ing media."

ACTIONS = {
    "open google": lambda: open_url("https://www.google.com", "Google"),
    "open youtube": lambda: open_url("https://www.youtube.com", "YouTube"),
    "open spotify": lambda: open_url("https://open.spotify.com", "Spotify"),
    "open netflix": lambda: open_url("https://www.netflix.com", "Netflix"),
    "open discord": lambda: open_url("https://discord.com/app", "Discord"),
    "weather": get_weather,
    "location": get_location,
    "alarm": open_alarm,
    "volume up": lambda: change_volume("up"),
    "volume down": lambda: change_volume("down"),
    "mute": lambda: change_volume("mute"),
    "play": lambda: control_media("play"),
    "pause": lambda: control_media("pause"),
}

# ---------------- NEURAL TTS (EDGE-TTS) ----------------
def speak_thread(text):
    async def _speak_async():
        try:
            voice = "en-US-ChristopherNeural" 
            communicate = edge_tts.Communicate(text, voice)
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
                tmp_path = tmp_file.name
                
            await communicate.save(tmp_path)
            
            pygame.mixer.music.load(tmp_path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
                
            pygame.mixer.music.unload()
            os.remove(tmp_path)
        except Exception as e:
            print(f"Speech error: {e}")

    asyncio.run(_speak_async())

def speak(text):
    threading.Thread(target=speak_thread, args=(text,), daemon=True).start()

# ---------------- OFFLINE STT (FASTER-WHISPER) ----------------
def listen_command():
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 300
    recognizer.dynamic_energy_threshold = True
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.8)
        audio = recognizer.listen(source)
        
    try:
        temp_wav = "temp_mic.wav"
        with open(temp_wav, "wb") as f:
            f.write(audio.get_wav_data())
            
        segments, info = whisper_model.transcribe(temp_wav, beam_size=5)
        command = " ".join([segment.text for segment in segments])
        
        if os.path.exists(temp_wav):
            os.remove(temp_wav)
            
        return command.strip().lower()
    except Exception as e:
        print(f"Transcription Error: {e}")
        return ""

# ---------------- CENTRAL COMMAND PROCESSOR (OLLAMA LLM) ----------------
def execute_command(command):
    root.after(0, lambda: insert_chat("You", command, "#A7F3D0"))

    if "time" in command:
        response = f"The time is {datetime.datetime.now().strftime('%I:%M %p')}"
    elif "date" in command:
        response = f"Today's date is {datetime.datetime.now().strftime('%d %B %Y')}"
    elif any(char in command for char in ['+', '-', '*', '/', '=']) or "calculate" in command:
        response = solve_math(command)
    elif "wikipedia" in command or "search for" in command:
        response = search_wikipedia(command)
    else:
        action_triggered = False
        for action_key in ACTIONS:
            if action_key in command:
                response = ACTIONS[action_key]()
                action_triggered = True
                break
                
        if not action_triggered:
            try:
                llm_response = ollama.chat(model='llama3', messages=[
                    {
                        'role': 'system', 
                        'content': 'You are Jarvis, a highly intelligent voice assistant. Keep responses brief, helpful, and natural (1-2 sentences max).'
                    },
                    {'role': 'user', 'content': command}
                ])
                response = llm_response['message']['content']
            except Exception as e:
                response = "I am having trouble connecting to my local language model."
                print(f"Ollama Error: {e}")

    root.after(0, lambda: insert_chat("Jarvis", response, ACCENT_COLOR))
    speak(response)

# ---------------- WAKE WORD LISTENER ----------------
def start_glow():
    chat_frame.configure(border_color=ACCENT_COLOR)

def stop_glow():
    chat_frame.configure(border_color=BG_COLOR)

def wake_word_listener():
    global porcupine, pa, audio_stream
    if not PICOVOICE_ACCESS_KEY:
        root.after(0, lambda: status_label.configure(text="API Key Missing!", text_color=BTN_STOP))
        return

    porcupine = pvporcupine.create(access_key=PICOVOICE_ACCESS_KEY, keywords=[WAKE_KEYWORD])
    pa = pyaudio.PyAudio()
    audio_stream = pa.open(
        rate=porcupine.sample_rate, channels=1, format=pyaudio.paInt16,
        input=True, frames_per_buffer=porcupine.frame_length
    )

    root.after(0, lambda: status_label.configure(text="Listening for wake word...", text_color=ACCENT_COLOR))

    while listening_active:
        pcm = audio_stream.read(porcupine.frame_length, exception_on_overflow=False)
        pcm = struct.unpack_from("h" * porcupine.frame_length, pcm)

        if porcupine.process(pcm) >= 0:
            root.after(0, start_glow)
            speak("Yes, I am listening")
            
            root.after(0, lambda: status_label.configure(text="Processing command...", text_color=BTN_START))
            command = listen_command()
            
            if command:
                execute_command(command)
                
            root.after(0, stop_glow)
            root.after(0, lambda: status_label.configure(text="Listening for wake word...", text_color=ACCENT_COLOR))

# ---------------- TEXT INPUT HANDLER ----------------
def process_text_command(event=None):
    command = text_entry.get().strip().lower()
    if not command:
        return
    text_entry.delete(0, "end")
    threading.Thread(target=execute_command, args=(command,), daemon=True).start()

def insert_chat(sender, text, color):
    chat_area.configure(state="normal")
    chat_area.insert("end", f"{sender}: ", "sender")
    chat_area.insert("end", f"{text}\n\n", "text")
    chat_area.tag_config("sender", foreground=color, font=("Segoe UI", 12, "bold"))
    chat_area.tag_config("text", foreground=FG_COLOR, font=("Segoe UI", 12))
    chat_area.see("end")
    chat_area.configure(state="disabled")

def start_listening():
    global listening_active
    if not listening_active:
        listening_active = True
        threading.Thread(target=wake_word_listener, daemon=True).start()

def stop_assistant():
    global listening_active
    listening_active = False
    if audio_stream: audio_stream.stop_stream(); audio_stream.close()
    if pa: pa.terminate()
    if porcupine: porcupine.delete()
    stop_glow()
    status_label.configure(text="System Offline", text_color=BTN_STOP)

# ---------------- GUI LAYOUT ----------------
root = ctk.CTk()
root.title("Jarvis AI")
root.geometry("560x700")
root.configure(fg_color=BG_COLOR)
root.resizable(False, False)

title_label = ctk.CTkLabel(root, text="J.A.R.V.I.S.", font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"), text_color=ACCENT_COLOR)
title_label.pack(pady=(20, 5))

status_label = ctk.CTkLabel(root, text="System Offline", font=ctk.CTkFont(family="Segoe UI", size=12, slant="italic"), text_color=FG_COLOR)
status_label.pack(pady=(0, 10))

chat_frame = ctk.CTkFrame(root, fg_color=CHAT_BG, corner_radius=15, border_width=2, border_color=BG_COLOR)
chat_frame.pack(padx=30, opacity=1, pady=5, fill="both", expand=True)

chat_area = ctk.CTkTextbox(chat_frame, fg_color="transparent", text_color=FG_COLOR, wrap="word")
chat_area.pack(padx=10, pady=10, fill="both", expand=True)
chat_area.configure(state="disabled")

input_frame = ctk.CTkFrame(root, fg_color="transparent")
input_frame.pack(padx=30, pady=(10, 5), fill="x")

text_entry = ctk.CTkEntry(input_frame, placeholder_text="Type a command and press Enter...", 
                          font=ctk.CTkFont(family="Segoe UI", size=13), height=40, corner_radius=8)
text_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
text_entry.bind("<Return>", process_text_command)

btn_send = ctk.CTkButton(input_frame, text="Send", fg_color=ACCENT_COLOR, text_color=BG_COLOR,
                         hover_color="#00B8CC", font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
                         corner_radius=8, width=80, height=40, command=process_text_command)
btn_send.pack(side="right")

btn_frame = ctk.CTkFrame(root, fg_color="transparent")
btn_frame.pack(pady=(10, 20))

btn_start = ctk.CTkButton(btn_frame, text="Start Listening", fg_color=BTN_START, hover_color=BTN_START_HOVER, 
                          font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), corner_radius=8, width=160, height=40, command=start_listening)
btn_start.grid(row=0, column=0, padx=15)

btn_stop = ctk.CTkButton(btn_frame, text="Stop System", fg_color=BTN_STOP, hover_color=BTN_STOP_HOVER, 
                         font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), corner_radius=8, width=160, height=40, command=stop_assistant)
btn_stop.grid(row=0, column=1, padx=15)

root.mainloop()