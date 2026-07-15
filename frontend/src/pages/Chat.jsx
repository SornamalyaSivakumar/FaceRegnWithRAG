// src/pages/Chat.jsx
import { useEffect, useState, useRef } from "react";

export default function Chat() {
  const [messages, setMessages] = useState([
    { sender: "bot", text: "Hi 👋, I’m your FaceAI assistant. Ask me about registered faces!", time: new Date().toLocaleTimeString() },
  ]);
  const [input, setInput] = useState("");
  const ws = useRef(null);
  const chatEndRef = useRef(null);

  // Connect to WebSocket server
  useEffect(() => {
    ws.current = new WebSocket("ws://localhost:8080"); // Node.js WebSocket server

    ws.current.onmessage = (event) => {
      const botReply = JSON.parse(event.data);
      setMessages((prev) => [
        ...prev,
        { sender: "bot", text: botReply.text, time: botReply.time || new Date().toLocaleTimeString() },
      ]);
    };

    ws.current.onopen = () => console.log("✅ Connected to WebSocket server");
    ws.current.onclose = () => console.log("❌ Disconnected from WebSocket server");
    ws.current.onerror = (err) => console.error("⚠️ WebSocket error:", err);

    return () => {
      ws.current && ws.current.close();
    };
  }, []);

  // Auto scroll to bottom when new messages arrive
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Handle send message
  const sendMessage = () => {
    if (input.trim() === "") return;

    setMessages((prev) => [
      ...prev,
      { sender: "user", text: input, time: new Date().toLocaleTimeString() },
    ]);

    ws.current.send(JSON.stringify({ query: input }));
    setInput("");
  };

  return (
    <div className="flex flex-col h-[80vh] max-w-2xl mx-auto p-4 
      bg-gray-100 dark:bg-gray-900 text-gray-900 dark:text-gray-100 rounded-lg shadow-md">
      
      <h2 className="text-2xl font-bold mb-4 text-center">Chat with FaceAI</h2>

      {/* Chat window */}
      <div className="flex-1 overflow-y-auto border rounded-lg p-4 
        bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-700">
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`mb-3 flex ${msg.sender === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`px-4 py-2 rounded-lg max-w-[75%] ${
                msg.sender === "user"
                  ? "bg-blue-600 text-white"
                  : "bg-gray-200 dark:bg-gray-700 dark:text-gray-100"
              }`}
            >
              <div>{msg.text}</div>
              <div className="text-xs opacity-70 mt-1 text-right">
                {msg.time}
              </div>
            </div>
          </div>
        ))}
        <div ref={chatEndRef} />
      </div>

      {/* Input box */}
      <div className="flex mt-4">
        <input
          type="text"
          placeholder="Ask about registered faces..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && sendMessage()}
          className="flex-1 border rounded-l-lg px-3 py-2 
            bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100
            border-gray-300 dark:border-gray-700 
            focus:outline-none focus:ring focus:ring-blue-500"
        />
        <button
          onClick={sendMessage}
          disabled={!input.trim()}
          className={`px-4 py-2 rounded-r-lg text-white ${
            input.trim()
              ? "bg-blue-600 hover:bg-blue-700"
              : "bg-gray-400 cursor-not-allowed"
          }`}
        >
          Send
        </button>
      </div>
    </div>
  );
}

/*import { useEffect, useState, useRef } from "react";

export default function Chat() {
  const [messages, setMessages] = useState([
    { sender: "bot", text: "Hi 👋, I’m your FaceAI assistant. Ask me about registered faces!" },
  ]);
  const [input, setInput] = useState("");
  const ws = useRef(null);
  const chatEndRef = useRef(null);

  // Connect to WebSocket server
  useEffect(() => {
    ws.current = new WebSocket("ws://localhost:8080"); // Node.js WebSocket server

    ws.current.onmessage = (event) => {
      const botReply = JSON.parse(event.data);
      setMessages((prev) => [...prev, { sender: "bot", text: botReply.text }]);
    };

    ws.current.onopen = () => console.log("✅ Connected to WebSocket server");
    ws.current.onclose = () => console.log("❌ Disconnected from WebSocket server");
    ws.current.onerror = (err) => console.error("⚠️ WebSocket error:", err);

    return () => {
      ws.current && ws.current.close();
    };
  }, []);

  // Auto scroll to bottom when new messages arrive
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Handle send message
  const sendMessage = () => {
    if (input.trim() === "") return;

    setMessages((prev) => [...prev, { sender: "user", text: input }]);
    ws.current.send(JSON.stringify({ query: input }));
    setInput("");
  };

  return (
    <div className="flex flex-col h-[80vh] max-w-2xl mx-auto p-4 
      bg-gray-100 dark:bg-gray-900 text-gray-900 dark:text-gray-100 rounded-lg shadow-md">
      
      <h2 className="text-2xl font-bold mb-4 text-center">Chat with FaceAI</h2>

      <div className="flex-1 overflow-y-auto border rounded-lg p-4 
        bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-700">
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`mb-3 flex ${msg.sender === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`px-4 py-2 rounded-lg max-w-[75%] ${
                msg.sender === "user"
                  ? "bg-blue-600 text-white"
                  : "bg-gray-200 dark:bg-gray-700 dark:text-gray-100"
              }`}
            >
              {msg.text}
            </div>
          </div>
        ))}
        <div ref={chatEndRef} />
      </div>

      <div className="flex mt-4">
        <input
          type="text"
          placeholder="Ask about registered faces..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && sendMessage()}
          className="flex-1 border rounded-l-lg px-3 py-2 
            bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100
            border-gray-300 dark:border-gray-700 
            focus:outline-none focus:ring focus:ring-blue-500"
        />
        <button
          onClick={sendMessage}
          disabled={!input.trim()}
          className={`px-4 py-2 rounded-r-lg text-white ${
            input.trim()
              ? "bg-blue-600 hover:bg-blue-700"
              : "bg-gray-400 cursor-not-allowed"
          }`}
        >
          Send
        </button>
      </div>
    </div>
  );
}
*/