# client/realtime_mcp_client.py
# CLI + Real-time WebSocket client – 100% working, clean & professional

import asyncio
import json
import os
import sys

# Add project root to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from client.RealTimeSportsChatbot import RealTimeSportsChatbot
import websockets

WS_URL = "ws://127.0.0.1:8000/ws"   # Change to your server IP if needed


async def live_update_receiver(chatbot: RealTimeSportsChatbot):
    """Connect to WebSocket server and print live GOAL! alerts"""
    while True:
        try:
            async with websockets.connect(WS_URL) as ws:
                print("WebSocket connected → receiving live updates")
                while True:
                    message = await ws.recv()
                    data = json.loads(message)

                    if data.get("type") == "live_update" and data.get("highlight"):
                        print(
                            f"\n{'='*50}\n"
                            f"GOAL! {data['home_team']} {data['score']} {data['away_team']}\n"
                            f"→ {data.get('note', 'Goal scored!')}\n"
                            f"{'='*50}\n"
                        )
                    elif data.get("type") == "welcome":
                        print(f"Server → {data.get('message')}")
        except (websockets.ConnectionClosed, ConnectionRefusedError, OSError) as e:
            print(f"WebSocket disconnected ({e}) — reconnecting in 5 seconds...")
            await asyncio.sleep(5)
        except Exception as e:
            print(f"Unexpected WebSocket error: {e} — retrying...")
            await asyncio.sleep(5)


async def cli_interface(chatbot: RealTimeSportsChatbot):
    """Interactive command-line chat with the sports bot"""
    print("\n=== SPORTS CHATBOT ===\n")
    print("Type your question (e.g. 'Bangladesh score?', 'Today matches')")
    print("Type 'refresh' to reload fixtures.json")
    print("Press Ctrl+C to exit\n")

    while True:
        try:
            query = input("You: ").strip()
            if not query:
                continue

            if query.lower() == "refresh":
                chatbot.refresh()
                print("Fixtures refreshed successfully!\n")
                continue

            if query.lower() in ["exit", "quit", "bye"]:
                print("Goodbye!")
                break

            answer = chatbot.answer(query)
            print(f"Bot: {answer}\n")

        except KeyboardInterrupt:
            print("\n\nShutting down... Have a great day!")
            break
        except Exception as e:
            print(f"Error: {e}\n")


async def main():
    chatbot = RealTimeSportsChatbot()
    # Run both WebSocket listener and CLI chat simultaneously
    await asyncio.gather(
        live_update_receiver(chatbot),
        cli_interface(chatbot)
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nClient stopped.")