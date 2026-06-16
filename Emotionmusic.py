import os
os.add_dll_directory(r"C:\Program Files\VideoLAN\VLC")

import cv2
import threading
import tkinter as tk
import time
import numpy as np
from deepface import DeepFace
import customtkinter as ctk
from PIL import Image, ImageTk
import yt_dlp
import vlc

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

app = ctk.CTk()
app.title("Emotion-Based Music Player 3000")
app.geometry("1100x800")

emotion_var = ctk.StringVar(value="Detecting Emotion...")
song_var = ctk.StringVar(value="Initializing Music...")
last_emotion = ""
player = None
running = True

bg_frame = ctk.CTkFrame(app, fg_color="#0d0f1e", corner_radius=0)
bg_frame.place(relwidth=1, relheight=1)

main_frame = ctk.CTkFrame(bg_frame, fg_color="#131729", corner_radius=25, border_width=3, border_color="#00ffff", width=1000, height=700)
main_frame.place(relx=0.5, rely=0.5, anchor="center")

video_frame = ctk.CTkFrame(main_frame, fg_color="#141c2f", border_width=2, border_color="#ff00ff", corner_radius=20)
video_frame.pack(pady=20)

video_label = ctk.CTkLabel(video_frame, text="")
video_label.pack()

emotion_label = ctk.CTkLabel(main_frame, textvariable=emotion_var, font=ctk.CTkFont("Arial", size=32, weight="bold"), text_color="#00ffff")
emotion_label.pack(pady=(20, 5))

song_title_label = ctk.CTkLabel(main_frame, textvariable=song_var, font=ctk.CTkFont("Arial", size=20, weight="bold"), text_color="#ff00ff")
song_title_label.pack(pady=(0, 15))

visualizer_frame = ctk.CTkFrame(main_frame, fg_color="#0f0f1f", corner_radius=20, border_color="#8e44ad", border_width=2)
visualizer_frame.pack(pady=10)

visualizer_canvas = tk.Canvas(visualizer_frame, width=700, height=120, bg="#0f0f1f", highlightthickness=0)
visualizer_canvas.pack(pady=10)

bars = []
bar_width = 12
gap = 4
num_bars = 45

for i in range(num_bars):
    x = i * (bar_width + gap)
    bar = visualizer_canvas.create_rectangle(x, 120, x + bar_width, 120, fill="#00ffff", outline="")
    bars.append(bar)

def animate_visualizer():
    if not running:
        return
    for bar in bars:
        height = np.random.randint(25, 110)
        coords = visualizer_canvas.coords(bar)
        visualizer_canvas.coords(bar, coords[0], 120 - height, coords[2], 120)
    app.after(80, animate_visualizer)

def pulse_emotion():
    colors = ["#00ffff", "#ff00ff", "#8e44ad", "#00ffd5"]
    idx = 0
    def cycle():
        nonlocal idx
        emotion_label.configure(text_color=colors[idx % len(colors)])
        idx += 1
        if running:
            emotion_label.after(400, cycle)
    cycle()

def search_youtube_video(emotion):
    emotion_to_query = {
        "Happy": "happy upbeat pop songs",
        "Sad": "emotional hindi songs",
        "Angry": "aggressive rap music",
        "Neutral": "lofi chillhop mix",
        "Surprise": "exciting edm tracks",
        "Fear": "calming piano music",
        "Disgust": "motivational workout music"
    }
    query = emotion_to_query.get(emotion, "relaxing ambient music")
    ydl_opts = {
        "quiet": True,
        "noplaylist": True,
        "extract_flat": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        result = ydl.extract_info(f"ytsearch1:{query}", download=False)
        video = result["entries"][0]
        url = f"https://www.youtube.com/watch?v={video['id']}"
        title = video["title"]
    return url, title
def stream_youtube_audio(url):
    global player
    if player:
        player.stop()
    ydl_opts = {"format": "bestaudio/best", "quiet": False, "noplaylist": True}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            audio_url = info.get("url") or info["formats"][-1]["url"]
            print("[DEBUG] Got audio URL")
        instance = vlc.Instance("--no-xlib")
        player = instance.media_player_new()
        media = instance.media_new(audio_url)
        player.set_media(media)
        time.sleep(1)
        player.play()
        print("[DEBUG] VLC playing")
        app.after(100, animate_visualizer)
    except Exception as e:
        print(f"[ERROR] {e}")

def play_for_emotion(emotion):
    try:
        url, title = search_youtube_video(emotion)
        song_var.set(f"Now Playing: {title}")
        stream_youtube_audio(url)
    except Exception as e:
        print(f"[ERROR] play_for_emotion: {e}")

def start_camera():
    cap = cv2.VideoCapture(0)
    def detect_emotion():
        global last_emotion
        while running:
            ret, frame = cap.read()
            if not ret:
                continue
            try:
                result = DeepFace.analyze(frame, actions=["emotion"], enforce_detection=False)
                emotion = result[0]["dominant_emotion"].capitalize()
                emotion_var.set(f"Emotion: {emotion}")
                if emotion != last_emotion:
                    last_emotion = emotion
                    threading.Thread(target=lambda: play_for_emotion(emotion), daemon=True).start()
            except Exception as e:
                print(f"[WARN] {e}")
                emotion_var.set("Emotion: Unknown")
            time.sleep(2)
    threading.Thread(target=detect_emotion, daemon=True).start()
    def update_frame():
        if running:
            ret, frame = cap.read()
            if ret:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(rgb)
                imgtk = ImageTk.PhotoImage(image=img)
                video_label.imgtk = imgtk
                video_label.configure(image=imgtk)
        video_label.after(30, update_frame)
    update_frame()

def on_closing():
    global running
    running = False
    if player:
        player.stop()
    app.destroy()

app.protocol("WM_DELETE_WINDOW", on_closing)
start_camera()
pulse_emotion()
animate_visualizer()
app.mainloop()
