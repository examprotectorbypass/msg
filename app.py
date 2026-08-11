import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

# --- Connection Manager (tracks active clients) ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                pass

manager = ConnectionManager()

# --- FastAPI App ---
app = FastAPI()

# --- CORS Middleware ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Health Check Endpoint ---
@app.get("/health")
async def health_check():
    return {"status": "ok", "connections": len(manager.active_connections)}

# --- Main WebSocket Endpoint ---
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    employee_name = "Unknown"
    try:
        while True:
            data = await websocket.receive_text()
            print(f"Received: {data}")
            
            # Parse the incoming message
            try:
                json_data = json.loads(data)
                if json_data.get("type") == "employee_connect":
                    employee_name = json_data.get("name", "Unknown")
                    print(f"✅ Employee '{employee_name}' connected.")
                else:
                    # Broadcast the message to all connected clients
                    await manager.broadcast(data)
            except json.JSONDecodeError:
                # If not JSON, treat as a simple text message
                await manager.broadcast(json.dumps({
                    "type": "broadcast",
                    "text": data
                }))
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print(f"❌ Employee '{employee_name}' disconnected.")
