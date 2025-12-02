# client/RealTimeSportsChatbot.py
# Fully English version – clean, professional, and production-ready

import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# Path to fixtures
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "fixtures.json"

# System prompt (English + Bengali support)
SYSTEM_PROMPT = """You are a professional multi-sport commentator (Football + Cricket).
Use ONLY the match data provided below.
answer when matching with question context.
Answer in Bengali if the user asks in Bengali, otherwise answer in English.
Be short, accurate, and exciting when a match is live.
Never use emojis.
Your job is to provide factual match information only.
Never discuss politics, religion, violence, or anything outside sports.
Always respond based on the match data provided and give detailed answers about scores, teams, and fixtures.
Answer in the same language as the user (English or Bengali).
Be concise and accurate.
If the user asks about any match, score, or next game → answer from the data.
If the question is off-topic → reply: "I only talk about football and cricket. Ask me about matches!" """

class RealTimeSportsChatbot:
    def __init__(self):
        self.live_fixtures: List[Dict] = self._load_all_data()
        self.model = genai.GenerativeModel("gemini-2.5-flash", system_instruction=SYSTEM_PROMPT)
        print(f"[Bot] Loaded {len(self.live_fixtures)} matches")

    def _load_all_data(self) -> List[Dict]:
        """Load all matches from fixtures.json"""
        if not DATA_PATH.exists():
            print("[Bot] fixtures.json not found!")
            return []

        try:
            with open(DATA_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Add default values if missing
            for match in data:
                if "score" not in match:
                    match["score"] = "vs"
                if match.get("status") == "live" and "current_minute" not in match:
                    match["current_minute"] = 45

            return data
        except Exception as e:
            print(f"[Bot] Error loading fixtures.json: {e}")
            return []

    def refresh(self):
        """Reload data from fixtures.json (useful when you edit the file)"""
        print("[Bot] Refreshing match data...")
        self.live_fixtures = self._load_all_data()

    def _make_context(self) -> str:
        """Create up-to-date context string with today's matches"""
        today = "2025-12-01"
        lines = [f"Today's date: {today} (UTC)", "Matches:"]
        for m in self.live_fixtures:
            if m.get("date", "2099") >= today:
                status = m["status"]
                score = m.get("score", "vs")
                time = m.get("time", "?")
                note = m.get("note", "")
                live_tag = "LIVE" if status == "live" else status.upper()
                line = f"• {m['home_team']} {score} {m['away_team']} — {m['competition']} — {time} UTC [{live_tag}] {note}".strip()
                lines.append(line)
        return "\n".join(lines)

    def answer(self, query: str) -> str:
        """Generate answer using current match data + Gemini"""
        context = self._make_context()
        try:
            response = self.model.generate_content(
                [context, "\nQuestion:", query],
                generation_config=genai.GenerationConfig(
                    temperature=0.3,
                    max_output_tokens=200
                )
            )
            return response.text.strip()
        except Exception as e:
            print(f"[Bot] Gemini API error: {e}")
            return "Sorry, something went wrong. Please try again."