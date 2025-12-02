# server/mcp_server.py
# FINAL VERSION – Real CricAPI + Local Fallback (December 2025)

import asyncio
import json
import random
from datetime import datetime, timezone
from pathlib import Path

import requests
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# ================= CONFIG =================
CRICAPI_KEY = "5831a20f-600d-47e5-abbe-856c6ac34e1c"
CRICAPI_URL = "https://api.cricapi.com/v1/currentMatches"

# Optional local JSON fallback
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "fixtures.json"

app = FastAPI(title="BD Cricket Live Server")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

local_fixtures = []
match_states = {}  # For local simulated matches


def load_local_fixtures():
    global local_fixtures
    if not DATA_PATH.exists():
        print("[Local] fixtures.json not found – skipping local fallback")
        return
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        today = datetime.now().strftime("%Y-%m-%d")
        local_fixtures = [m for m in data if m.get("date", "2099") >= today]
        print(f"[Local] Loaded {len(local_fixtures)} fixtures from JSON")
    except Exception as e:
        print(f"[Local] Error loading fixtures.json: {e}")


def get_live_cricket_matches():
    """Fetch real matches from CricAPI – returns one match payload"""
    try:
        params = {"apikey": CRICAPI_KEY, "offset": 0}
        response = requests.get(CRICAPI_URL, params=params, timeout=12)
        print(f"[CricAPI] Status {response.status_code}")

        if response.status_code != 200:
            print(f"[CricAPI] Failed: {response.text[:200]}")
            return None

        raw = response.json()
        matches = raw.get("data", [])
        print(f"[CricAPI] Received {len(matches)} matches")

        if not matches:
            return None

        # 1. Find truly LIVE match
        for m in matches:
            if m.get("matchStarted") and not m.get("matchEnded"):
                print(f"[CricAPI] LIVE match found: {m['name']}")
                return format_match_payload(m, is_live=True)

        # 2. Fallback: most recent completed match
        for m in matches:
            if m.get("matchEnded"):
                print(f"[CricAPI] Recent result: {m['name']}")
                return format_match_payload(m, is_live=False)

        # 3. Absolute fallback
        print(f"[CricAPI] Using first available match")
        return format_match_payload(matches[0], is_live=False)

    except Exception as e:
        print(f"[CricAPI] Exception: {e}")
        return None


def format_match_payload(m: dict, is_live: bool):
    """Convert CricAPI match → WebSocket payload"""
    teams = m.get("teams", ["Team A", "Team B"])
    team1, team2 = teams[0], teams[1]

    # Build score string
    score_str = "vs"
    if m.get("score"):
        innings = []
        for s in m["score"]:
            if "r" in s and "w" in s:
                ov = s.get("o", "?")
                innings.append(f"{s['r']}/{s['w']} ({ov} ov)")
        if innings:
            score_str = " | ".join(innings[-2:])  # last two innings

    status = m.get("status", "Unknown")
    if is_live:
        status = f"{status} • LIVE"

    return {
        "type": "live_update",
        "source": "cricapi",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "match_id": m.get("id"),
        "home_team": team1,
        "away_team": team2,
        "competition": m.get("name", "Cricket Match"),
        "venue": m.get("venue", "Unknown Venue"),
        "match_type": m.get("matchType", "t20").upper(),
        "score": score_str,
        "status": "LIVE" if is_live else "FINISHED",
        "note": status,
        "highlight": is_live or "won" in status.lower() or "win" in status.lower(),
        "date": m.get("date", "")[:10]
    }


# =============== Local Simulation (Fallback) ===============
def simulate_local_match(match):
    mid = match["match_id"]
    if mid not in match_states:
        match_states[mid] = {
            "home_score": 0,
            "away_score": 0,
            "minute": 0,
            "status": "scheduled",
            "events": []
        }
    s = match_states[mid]

    if s["status"] == "scheduled" and random.random() < 0.25:
        s["status"] = "live"
        s["events"].append("Match started!")

    if s["status"] == "live":
        s["minute"] += random.randint(5, 12)
        if random.random() < 0.15:
            scorer = random.choice(["Shakib", "Litton", "Mushfiq", "Taskin"])
            s["home_score"] += 1
            s["events"].append(f"GOAL! {scorer} scores!")

        if s["minute"] >= 90:
            s["status"] = "finished"
            s["events"].append("Full Time!")

    return s


# =============== WebSocket Manager ===============
class ConnectionManager:
    def __init__(self):
        self.clients: set[WebSocket] = set()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.clients.add(ws)

    def disconnect(self, ws: WebSocket):
        self.clients.discard(ws)

    async def broadcast(self, data: dict):
        if not self.clients:
            return
        message = json.dumps(data, ensure_ascii=False)
        dead = []
        for ws in self.clients:
            try:
                await ws.send_text(message)
            except:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    await websocket.send_json({
        "type": "welcome",
        "message": "Connected to BD Cricket Live Server – Real + Simulated"
    })
    try:
        while True:
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        manager.disconnect(websocket)


@app.on_event("startup")
async def startup():
    load_local_fixtures()

    async def broadcaster():
        while True:
            # 1. Try real CricAPI first
            payload = get_live_cricket_matches()
            if payload:
                await manager.broadcast(payload)
                await asyncio.sleep(35)  # Update every ~30s when real data exists
                continue

            # 2. No internet or no matches → use local simulation
            if local_fixtures:
                match = random.choice(local_fixtures)
                state = simulate_local_match(match)
                payload = {
                    "type": "live_update",
                    "source": "local_simulation",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "match_id": match["match_id"],
                    "home_team": match["home_team"],
                    "away_team": match["away_team"],
                    "competition": match["competition"],
                    "score": f"{state['home_score']} - {state['away_score']}",
                    "minute": state["minute"] if state["status"] == "live" else None,
                    "status": state["status"].upper(),
                    "note": state["events"][-1] if state["events"] else "Scheduled",
                    "highlight": "GOAL" in " ".join(state.get("events", [])),
                }
                await manager.broadcast(payload)
                await asyncio.sleep(20)

            else:
                await asyncio.sleep(15)  # Nothing to send

    asyncio.create_task(broadcaster())


if __name__ == "__main__":
    print("BD Cricket Live Server STARTED")
    print("WebSocket: ws://127.0.0.1:8000/ws")
    uvicorn.run(app, host="127.0.0.1", port=8000)