from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import datetime
import requests
import webbrowser
import wikipedia
import threading
import os
from ddgs import DDGS
import xml.etree.ElementTree as ET
import ollama
from dotenv import load_dotenv
import pyautogui
import time
import winsound
import urllib.request
import re
import pygetwindow as gw

# --- VOICE DEPENDENCIES ---
import sys
try:
    import pyaudio
    HAS_VOICE = True
except ImportError:
    try:
        import pyaudiowpatch as pyaudio
        sys.modules['pyaudio'] = pyaudio # Alias for SpeechRecognition
        HAS_VOICE = True
        print("[Voice Info]: PyAudioWPatch aliased as pyaudio successfully.")
    except ImportError:
        HAS_VOICE = False
        print("[Voice Warning]: Voice modules missing. Running in text-only mode.")

import speech_recognition as sr

brave_path = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
webbrowser.register('brave', None, webbrowser.BackgroundBrowser(brave_path))

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class UserInput(BaseModel):
    command: str

# Shared State between Voice Thread and React UI
system_state = {
    "is_listening": False,
    "latest_voice_input": "",
    "latest_voice_response": "",
    "has_new_voice": False
}

# --- BULLETPROOF NEWS FETCH (Google News RSS) ---
def fetch_live_news():
    try:
        url = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            root = ET.fromstring(response.text)
            items = root.findall('./channel/item')
            headlines = []
            for item in items[:4]:
                title = item.find('title')
                if title is not None and title.text:
                    clean_title = title.text.split(' - ')[0]
                    headlines.append(clean_title)
            return headlines if headlines else ["No recent headlines found."]
    except Exception as e:
        print(f"News error: {e}")
    return ["Unable to connect to live news stream."]

# --- SEARCH AND RESPOND ---
def search_and_respond(user_prompt: str) -> str:
    results = ""
    try:
        with DDGS() as ddgs:
            search_results = list(ddgs.text(user_prompt, max_results=3))
            results = "\n".join([r['body'] for r in search_results])
    except Exception as e:
        print(f"Search failed: {e}")

    prompt_with_context = f"""
    Live Web Context:
    {results}

    User Question: {user_prompt}
    Answer concisely (1-2 sentences max) based on the live context above.
    """
    
    try:
        response = ollama.chat(model='llama3', messages=[
            {'role': 'system', 'content': 'You are Veronica, a concise AI desktop assistant.'},
            {'role': 'user', 'content': prompt_with_context}
        ])
        return response['message']['content']
    except Exception as e:
        print(f"Ollama Error: {e}")
        return "Local LLM model unreachable. Ensure Ollama is running."

def process_text_command(command: str) -> str:
    cmd = command.strip().lower()
    if not cmd:
        return "I didn't receive a valid command."

    # --- 1. INSTANT RESPONSES ---
    if cmd.startswith("play "):
        query = cmd.replace("play ", "").strip()
        
        if "on spotify" in query:
            song = query.replace("on spotify", "").strip()
            search_url = f"https://open.spotify.com/search/{song}"
            webbrowser.get('brave').open(search_url)
            return f"Opening Spotify to {song}."
            
        else:
            try:
                search_query = query.replace(" ", "+")
                html = urllib.request.urlopen(f"https://www.youtube.com/results?search_query={search_query}")
                video_ids = re.findall(r"watch\?v=(\S{11})", html.read().decode())
                
                if video_ids:
                    top_video = f"https://www.youtube.com/watch?v={video_ids[0]}"
                    webbrowser.get('brave').open(top_video)
                    return f"Playing {query} on YouTube."
                else:
                    return f"I couldn't find {query} on YouTube."
            except Exception as e:
                print(f"YouTube Error: {e}")
                return "I encountered an error trying to fetch the song."
        
    if cmd in ["hello", "hi", "hey", "veronica", "wake up"]:
        return "Hello! All subroutines are online and awaiting your command."
    
    elif cmd in ["how are you", "how are you doing", "status"]:
        return "All systems are functioning perfectly, thank you."
    elif cmd in ["who are you", "what are you"]:
        return "I am J.A.R.V.I.S, your personal AI assistant."

    # --- 2. LOCAL TOOLS & SYSTEM CONTROL ---
    if "time" in cmd:
        return f"The time is {datetime.datetime.now().strftime('%I:%M %p')}"
    
    elif "date" in cmd:
        return f"Today's date is {datetime.datetime.now().strftime('%d %B %Y')}"
        
    elif cmd.startswith("search google for ") or cmd.startswith("google "):
        query = cmd.replace("search google for ", "").replace("google ", "").strip()
        webbrowser.get('brave').open(f"https://www.google.com/search?q={query}")
        return f"Searching Google for {query}."
        
    elif cmd.startswith("open ") or cmd.startswith("launch "):
        target = cmd.replace("open ", "").replace("launch ", "").strip()
        
        custom_paths = {
            "my project": r"D:\AI.ML",
            "sis app": r"D:\final year projejct\SIS_app-main",
            "c drive": r"C:\\",
            "d drive": r"D:\\",
            "e drive": r"E:\\",
        }

        if target in custom_paths:
            os.startfile(custom_paths[target])
            return f"Opening {target}."
            
        elif target in ["google", "youtube", "facebook", "reddit", "github", "netflix", "spotify"]:
            webbrowser.get('brave').open(f"https://www.{target}.com")
            return f"Opening {target} in Brave."
            
        else:
            pyautogui.press('win')
            time.sleep(0.5)
            pyautogui.write(target)
            time.sleep(0.5)
            pyautogui.press('enter')
            return f"Accessing system to launch {target}."

    elif "wikipedia" in cmd:
        term = cmd.replace("wikipedia", "").strip()
        try:
            return wikipedia.summary(term, sentences=2)
        except Exception:
            return f"I couldn't find information on {term}."

    # --- 3. LIVE INTERNET SEARCH ---
    elif "search for" in cmd or "latest" in cmd or "current" in cmd or "live news" in cmd:
        return search_and_respond(cmd)

    elif "pause" in cmd or "stop music" in cmd or "resume" in cmd or "unpause" in cmd:
        try:
            brave_windows = gw.getWindowsWithTitle('Brave')
            if brave_windows:
                window = brave_windows[0]
                if window.isMinimized:
                    window.restore()
                window.activate()
                time.sleep(0.5) 
                pyautogui.press('k') 
                return "Toggled media playback."
            else:
                return "I couldn't find an active Brave browser window."
        except Exception:
            pyautogui.press("playpause") 
            return "Attempted to toggle media."

    elif "mute" in cmd or "silence" in cmd:
        pyautogui.press("volumemute")
        return "System audio muted."

    elif "unmute" in cmd:
        pyautogui.press("volumeunmute")
        return "System audio unmuted."
        
    elif "volume up" in cmd or "increase volume" in cmd or "turn it up" in cmd or "louder" in cmd:
        for _ in range(5):
            pyautogui.press("volumeup")
        return "Increasing system volume."
        
    elif "volume down" in cmd or "decrease volume" in cmd or "lower volume" in cmd or "lower the volume" in cmd or "turn it down" in cmd or "quieter" in cmd:
        for _ in range(5):
            pyautogui.press("volumedown")
        return "Decreasing system volume."
        
    elif "volume max" in cmd or "max volume" in cmd or "100%" in cmd:
        for _ in range(50):
            pyautogui.press("volumeup")
        return "Volume set to maximum."

    # ⏱️ Background Timers
    elif cmd.startswith("set timer") or cmd.startswith("set a timer"):
        minutes, seconds = 0, 0
        if "minute" in cmd:
            try:
                minutes = int(''.join(filter(str.isdigit, cmd.split("minute")[0].split()[-1])))
            except: pass
        if "second" in cmd:
            try:
                seconds = int(''.join(filter(str.isdigit, cmd.split("second")[0].split()[-1])))
            except: pass
            
        total_seconds = (minutes * 60) + seconds
        
        if total_seconds > 0:
            def background_alarm(t):
                time.sleep(t)
                winsound.Beep(1000, 2000) 
                
            threading.Thread(target=background_alarm, args=(total_seconds,), daemon=True).start()
            return f"Timer started for {minutes} minutes and {seconds} seconds."
        else:
            return "I couldn't understand the time duration."

    # ✉️ Automated Messaging (Email, WhatsApp, Discord)
    elif cmd.startswith("email ") or cmd.startswith("whatsapp ") or cmd.startswith("discord "):
        contacts = {}
        
        platform = cmd.split(" ")[0] 
        parts = cmd.replace(platform + " ", "").split(" ", 1)
        
        if len(parts) == 2:
            target = parts[0]
            message = parts[1]
            
            if platform == "email":
                email_address = contacts.get(target, {}).get("email", target)
                webbrowser.open(f"mailto:{email_address}?subject=Message from veronica&body={message}")
                return f"Drafting email to {target}."
                
            elif platform == "whatsapp":
                phone = contacts.get(target, {}).get("whatsapp", target)
                webbrowser.get('brave').open(f"https://web.whatsapp.com/send?phone={phone}&text={message}")
                time.sleep(10) 
                pyautogui.press('enter')
                return f"Message automatically sent to {target} on WhatsApp."
                
            elif platform == "discord":
                discord_username = contacts.get(target, {}).get("discord", target)
                pyautogui.press('win')
                time.sleep(0.5)
                pyautogui.write('discord')
                time.sleep(1) 
                pyautogui.press('enter')
                time.sleep(2.5) 
                pyautogui.hotkey('ctrl', 'k') 
                time.sleep(1.5) 
                pyautogui.write(discord_username, interval=0.05)
                time.sleep(2.5) 
                pyautogui.press('enter') 
                time.sleep(1.5)
                pyautogui.write(message, interval=0.05)
                time.sleep(0.5)
                pyautogui.press('enter') 
                return f"Message automatically sent to {target} on Discord."
        else:
            return f"Please specify a target and a message. For example: '{platform} ezio hello'."
    else:
        try:
            response = ollama.chat(model='llama3', messages=[
                {'role': 'system', 'content': 'You are Veronica, a concise and highly intelligent AI desktop assistant.'},
                {'role': 'user', 'content': cmd}
            ])
            return response['message']['content']
        except Exception as e:
            print(f"Ollama Error: {e}")
            return "Local LLM model unreachable. Ensure Ollama is running."
            
def start_wake_word_listener():
    recognizer = sr.Recognizer()
    microphone = sr.Microphone()

    print("✅ >>> [Voice Engine]: Calibrating microphone for ambient noise...")
    with microphone as source:
        recognizer.adjust_for_ambient_noise(source, duration=2)
        recognizer.dynamic_energy_threshold = True

    print("✅ >>> [Voice Engine]: Active! Waiting for wake word 'Veronica'...")

    while True:
        try:
            with microphone as source:
                audio = recognizer.listen(source, phrase_time_limit=3, timeout=5)
            
            transcript = recognizer.recognize_google(audio).lower()
            print(f"DEBUG: Heard: '{transcript}'")
            
            if "veronica" in transcript:
                print("🎙️ >>> [Wake Word Detected] 'Veronica' heard!")
                system_state["is_listening"] = True
                
                with microphone as source:
                    print("🎧 >>> Recording command...")
                    audio_cmd = recognizer.listen(source, phrase_time_limit=6)
                    
                    spoken_cmd = recognizer.recognize_google(audio_cmd)
                    print(f"🗣️ >>> You said: {spoken_cmd}")
                    
                    resp = process_text_command(spoken_cmd)
                    print(f"🤖 >>> Veronica replied: {resp}")
                    
                    system_state["latest_voice_input"] = spoken_cmd
                    system_state["latest_voice_response"] = resp
                    system_state["has_new_voice"] = True
                    
        except sr.UnknownValueError:
            pass
        except sr.RequestError:
            print("⚠️ >>> Voice Error: Internet connection dropped.")
        except Exception:
            pass
        finally:
            if system_state["is_listening"]:
                print("💤 >>> Command finished. Going back to sleep.")
            system_state["is_listening"] = False

@app.on_event("startup")
def startup_event():
    thread = threading.Thread(target=start_wake_word_listener, daemon=True)
    thread.start()

# --- ENDPOINTS ---
@app.get("/dashboard")
def get_dashboard():
    try:
        weather_res = requests.get("https://wttr.in/Valsad?format=%t+%C", timeout=3)
        weather = weather_res.text.strip() if weather_res.status_code == 200 else "Offline"
    except:
        weather = "Offline"

    return {
        "weather": weather,
        "news": fetch_live_news(),
        "is_listening": system_state["is_listening"],
        "has_new_voice": system_state["has_new_voice"],
        "voice_input": system_state["latest_voice_input"],
        "voice_response": system_state["latest_voice_response"]
    }

@app.post("/clear_voice")
def clear_voice():
    system_state["has_new_voice"] = False
    return {"status": "ok"}

@app.post("/command")
def http_command(user_input: UserInput):
    response_text = process_text_command(user_input.command)
    return {"sender": "Veronica", "text": response_text}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False)