
import threading
import requests

from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.core.window import Window

Window.clearcolor = (0.04, 0.06, 0.12, 1)

KV = '''
BoxLayout:
    orientation: 'vertical'
    padding: 12
    spacing: 10

    Label:
        text: '[b]JIMMY AI[/b] 🤖'
        markup: True
        font_size: '27sp'
        size_hint_y: None
        height: 55
        color: 0.2, 0.85, 1, 1

    TextInput:
        id: api
        hint_text: 'Collez votre clé API Gemini'
        password: True
        multiline: False
        size_hint_y: None
        height: 48

    ScrollView:
        do_scroll_x: False
        Label:
            id: chat
            text: 'Bonjour ! Je suis Jimmy AI.\\nComment puis-je vous aider ?'
            size_hint_y: None
            height: self.texture_size[1] + 30
            text_size: self.width - 20, None
            valign: 'top'
            color: 1, 1, 1, 1
            markup: False

    TextInput:
        id: question
        hint_text: 'Écrivez votre message...'
        multiline: False
        size_hint_y: None
        height: 50

    Button:
        text: 'ENVOYER'
        size_hint_y: None
        height: 52
        background_color: 0.05, 0.48, 0.9, 1
        on_release: app.send_message()
'''

class JimmyAI(App):

    history = []

    def build(self):
        self.title = "JIMMY AI"
        return Builder.load_string(KV)

    def add_text(self, text):
        self.root.ids.chat.text += "\\n\\n" + text

    def send_message(self):
        api = self.root.ids.api.text.strip()
        question = self.root.ids.question.text.strip()

        if not api or not question:
            self.add_text("Jimmy : Entrez votre clé API et votre message.")
            return

        self.root.ids.question.text = ""
        self.add_text("Vous : " + question)
        self.add_text("Jimmy : Je réfléchis...")

        threading.Thread(
            target=self.ask_gemini,
            args=(api, question),
            daemon=True
        ).start()

    def ask_gemini(self, api, question):
        try:
            base = "https://generativelanguage.googleapis.com/v1beta"

            r = requests.get(
                base + "/models",
                headers={"x-goog-api-key": api},
                timeout=30
            )
            r.raise_for_status()

            models = r.json().get("models", [])
            available = [
                m for m in models
                if "generateContent" in m.get(
                    "supportedGenerationMethods", []
                )
            ]

            preferred = [
                m for m in available
                if "flash" in m.get("name", "").lower()
            ]

            if not preferred:
                raise Exception("Aucun modèle Flash disponible.")

            model = preferred[0]["name"]

            self.history.append({
                "role": "user",
                "parts": [{"text": question}]
            })

            response = requests.post(
                base + "/" + model + ":generateContent",
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": api
                },
                json={
                    "systemInstruction": {
                        "parts": [{
                            "text": "Tu es Jimmy AI. Tu réponds toujours en français, avec gentillesse et précision."
                        }]
                    },
                    "contents": self.history[-20:]
                },
                timeout=90
            )
            response.raise_for_status()

            answer = response.json()["candidates"][0][
                "content"
            ]["parts"][0]["text"]

            self.history.append({
                "role": "model",
                "parts": [{"text": answer}]
            })

            Clock.schedule_once(
                lambda dt: self.add_text("Jimmy : " + answer)
            )

        except Exception as e:
            self.history.pop() if self.history else None
            Clock.schedule_once(
                lambda dt: self.add_text("Erreur : " + str(e))
            )

JimmyAI().run()
