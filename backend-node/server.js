// backend-node/server.js
import express from "express";
import { WebSocketServer } from "ws";
import cors from "cors";
import axios from "axios";

const app = express();
const PORT = 8080;

// Allow frontend to connect
app.use(cors());
app.use(express.json());

// Create WebSocket server
const wss = new WebSocketServer({ port: PORT });
console.log(`✅ WebSocket server running on ws://localhost:${PORT}`);

wss.on("connection", (ws) => {
  console.log("🔗 New client connected");

  ws.on("message", async (message) => {
    try {
      const data = JSON.parse(message);
      const userQuery = data.query;

      console.log("📩 User query:", userQuery);

      // Send query to Python backend
      const response = await axios.post("http://localhost:5000/chat", {
        query: userQuery,
      });

      const reply = response.data.response || "⚠️ No reply from backend";
      const time = response.data.timestamp || new Date().toISOString();

      // Send bot reply back to React client
      ws.send(JSON.stringify({ text: reply , time}));
    } catch (error) {
      if (error.response) {
    // Flask returned an error (400, 500, etc.)
    console.error("❌ Backend responded with error:", error.response.data);
    ws.send(JSON.stringify({
      text: `⚠️ Backend error: ${error.response.data.error || "Unknown error"}`,
    }));
  } else {
    // Connection/network issue
    console.error("❌ Request failed:", error.message);
    ws.send(JSON.stringify({ text: "⚠️ Could not reach backend server." }));
  }
    }
  });

  ws.on("close", () => {
    console.log("❌ Client disconnected");
  });
});
