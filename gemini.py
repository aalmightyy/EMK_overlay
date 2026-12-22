import io
import os
import threading
import tkinter as tk
from google import genai
from google.genai import types
from PIL import Image, ImageGrab
from pynput import keyboard

EMBEDDED_API_KEY = ""  # в репозитории пусто; при сборке подставляется из Secrets


def create_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY") or EMBEDDED_API_KEY
    if not api_key:
        raise RuntimeError("Не задан GEMINI_API_KEY")
    return genai.Client(api_key=api_key)


client = create_client()
MODEL = "gemini-3.5-flash-lite"
PROMPT = "Кратко и по делу ответь на вопрос или объясни, что изображено на скриншоте. Без воды."

root = None


def show_answer_popup(text: str):
    win = tk.Toplevel()
    win.title("Gemini")
    win.attributes("-topmost", True)
    win.geometry("420x260+20+20")
    win.configure(bg="#1e1e1e")

    txt = tk.Text(
        win, wrap="word", bg="#1e1e1e", fg="#f0f0f0",
        font=("Segoe UI", 10), padx=10, pady=10, relief="flat"
    )
    txt.insert("1.0", text)
    txt.config(state="disabled")
    txt.pack(expand=True, fill="both")

    btn = tk.Button(
        win, text="Закрыть (Esc)", command=win.destroy,
        bg="#333333", fg="#ffffff", relief="flat", pady=4
    )
    btn.pack(fill="x")
    win.bind("<Escape>", lambda e: win.destroy())


def ask_gemini(img: Image.Image):
    try:
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        image_bytes = buf.getvalue()

        response = client.models.generate_content(
            model=MODEL,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
                PROMPT,
            ],
        )
        answer = response.text or "Пустой ответ от модели."
    except Exception as e:
        answer = f"Ошибка запроса: {e}"

    root.after(0, lambda: show_answer_popup(answer))


def start_selection():
    overlay = tk.Toplevel(root)
    overlay.attributes("-fullscreen", True)
    overlay.attributes("-topmost", True)
    overlay.attributes("-alpha", 0.3)
    overlay.configure(bg="black", cursor="cross")

    canvas = tk.Canvas(overlay, bg="black", highlightthickness=0)
    canvas.pack(fill="both", expand=True)

    coords = {"x1": 0, "y1": 0, "rect": None}

    def on_press(e):
        coords["x1"], coords["y1"] = e.x, e.y
        coords["rect"] = canvas.create_rectangle(
            e.x, e.y, e.x, e.y, outline="#00e5ff", width=2
        )

    def on_drag(e):
        canvas.coords(coords["rect"], coords["x1"], coords["y1"], e.x, e.y)

    def on_release(e):
        x1, y1 = min(coords["x1"], e.x), min(coords["y1"], e.y)
        x2, y2 = max(coords["x1"], e.x), max(coords["y1"], e.y)
        overlay.destroy()

        if (x2 - x1) < 10 or (y2 - y1) < 10:
            return

        root.update()
        img = ImageGrab.grab(bbox=(x1, y1, x2, y2), all_screens=True)
        threading.Thread(target=ask_gemini, args=(img,), daemon=True).start()

    overlay.bind("<Button-1>", on_press)
    overlay.bind("<B1-Motion>", on_drag)
    overlay.bind("<ButtonRelease-1>", on_release)
    overlay.bind("<Escape>", lambda e: overlay.destroy())


def on_hotkey():
    root.after(0, start_selection)


def main():
    global root
    root = tk.Tk()
    root.withdraw()

    listener = keyboard.GlobalHotKeys({
        "<ctrl>+<alt>+q": on_hotkey,
    })
    listener.start()

    root.mainloop()


if __name__ == "__main__":
    main()
