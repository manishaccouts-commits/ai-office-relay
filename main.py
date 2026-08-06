"""
AI Office OS - Relay Server
----------------------------
Runs on a small always-on cloud server (Render / Railway / any VPS).
Both the laptop agent and your phone app connect OUT to this server,
so neither needs a fixed IP and it works over any network (WiFi or mobile data).

Endpoints:
  ws://<server>/ws/agent?token=SECRET   <- laptop agent connects here
  ws://<server>/ws/app?token=SECRET     <- phone app connects here

Messages are simple JSON and are relayed:
  phone -> agent   : {"action": "run", "task": "Run_AI_Assistant"}
  agent -> phone   : {"type": "status", "task": "Run_AI_Assistant", "state": "started"}
  agent -> phone   : {"type": "status", "task": "Run_AI_Assistant", "state": "finished", "code": 0}
  agent -> phone   : {"type": "log", "task": "Run_AI_Assistant", "line": "..."}
  agent -> phone   : {"type": "agent_online" | "agent_offline"}
"""

import os
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from typing import Set

app = FastAPI()

# Set this in your hosting provider's environment variables. Do NOT hardcode in real deployment.
AUTH_TOKEN = os.environ.get("RELAY_AUTH_TOKEN", "change-me-please")

agent_socket: WebSocket | None = None
app_sockets: Set[WebSocket] = set()


@app.get("/")
async def health():
    return {"status": "ok", "agent_connected": agent_socket is not None}


@app.websocket("/ws/agent")
async def ws_agent(websocket: WebSocket, token: str = Query(...)):
    global agent_socket
    if token != AUTH_TOKEN:
        await websocket.close(code=4401)
        return

    await websocket.accept()
    agent_socket = websocket
    await _broadcast_to_apps({"type": "agent_online"})
    print("Laptop agent connected.")

    try:
        while True:
            data = await websocket.receive_text()
            # Agent sends status/log updates -> forward to all connected phone apps
            await _broadcast_to_apps(json.loads(data))
    except WebSocketDisconnect:
        agent_socket = None
        await _broadcast_to_apps({"type": "agent_offline"})
        print("Laptop agent disconnected.")


@app.websocket("/ws/app")
async def ws_app(websocket: WebSocket, token: str = Query(...)):
    if token != AUTH_TOKEN:
        await websocket.close(code=4401)
        return

    await websocket.accept()
    app_sockets.add(websocket)
    await websocket.send_text(json.dumps({
        "type": "agent_online" if agent_socket else "agent_offline"
    }))

    try:
        while True:
            data = await websocket.receive_text()
            # Phone app sends a command -> forward to the laptop agent
            if agent_socket is not None:
                await agent_socket.send_text(data)
            else:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Laptop agent is offline. Is the laptop on and the agent running?"
                }))
    except WebSocketDisconnect:
        app_sockets.discard(websocket)


async def _broadcast_to_apps(message: dict):
    dead = set()
    for sock in app_sockets:
        try:
            await sock.send_text(json.dumps(message))
        except Exception:
            dead.add(sock)
    for sock in dead:
        app_sockets.discard(sock)
