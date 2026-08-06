# Relay Server

This is the piece in the middle. Your laptop and your phone both connect
OUT to this server — that's what lets it work over any WiFi or mobile
data, without worrying about IP addresses or port forwarding.

## Run locally (to test)
```
pip install -r requirements.txt
set RELAY_AUTH_TOKEN=pick-a-long-random-secret
uvicorn main:app --host 0.0.0.0 --port 8000
```

## Deploy for real (recommended: Render.com free/low-cost web service)
1. Push this `relay_server` folder to a GitHub repo.
2. On Render.com (or Railway.app): New -> Web Service -> connect the repo.
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
3. Add an environment variable `RELAY_AUTH_TOKEN` = a long random string
   (this is your shared secret — laptop agent and phone app must use the
   same value). Example: generate one with:
   `python -c "import secrets; print(secrets.token_hex(24))"`
4. Once deployed you'll get a URL like `https://your-app.onrender.com`.
   Your WebSocket URLs become:
   - `wss://your-app.onrender.com/ws/agent?token=YOUR_TOKEN`
   - `wss://your-app.onrender.com/ws/app?token=YOUR_TOKEN`

That URL + token are the two things you plug into the laptop agent
config and the phone app settings.

Free tiers on Render can "sleep" the relay after inactivity, which
would delay the first message. If you want zero-delay 24/7, a $5/mo
VPS (e.g. DigitalOcean, Hetzner) or Render's paid tier avoids that.
