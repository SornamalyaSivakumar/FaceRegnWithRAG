// src/pages/Registration.jsx
import { useRef, useState } from "react";
import Webcam from "react-webcam";

export default function Registration() {
  const webcamRef = useRef(null);
  const [name, setName] = useState("");
  const [status, setStatus] = useState("");

  const capture = async () => {
    if (!name.trim()) {
      setStatus("⚠️ Please enter a name before registering.");
      return;
    }

    const imageSrc = webcamRef.current.getScreenshot();
    if (!imageSrc) {
      setStatus("⚠️ Failed to capture image. Try again.");
      return;
    }

    try {
      const res = await fetch("http://localhost:5000/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, image: imageSrc }),
      });
      const data = await res.json();
      if (res.ok && data.success) {
        //const data = await res.json();
        setStatus(`✅ Registered ${data.name} at ${data.timestamp}`);
        setName("");
      } else {
        setStatus(`❌ Registration failed: ${data.error || "Unknown error"}`);
      }
    } catch (error) {
      console.error(error);
      setStatus("❌ Error connecting to backend.");
    }
  };

  return (
    <div className="flex flex-col items-center justify-center p-6 
      bg-gray-100 dark:bg-gray-900 text-gray-900 dark:text-gray-100 rounded-lg shadow-md">
      
      <h2 className="text-2xl font-bold mb-4">Face Registration</h2>

      <div className="border-4 border-gray-700 dark:border-gray-500 rounded-lg overflow-hidden mb-4">
        <Webcam
          ref={webcamRef}
          screenshotFormat="image/jpeg"
          width={400}
          height={300}
          videoConstraints={{ facingMode: "user" }}
        />
      </div>

      <input
        type="text"
        placeholder="Enter your name"
        value={name}
        onChange={(e) => setName(e.target.value)}
        className="border rounded px-3 py-2 mb-3 w-64
          bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100
          border-gray-300 dark:border-gray-700
          focus:outline-none focus:ring focus:ring-blue-500"
      />

      <button
        onClick={capture}
        className="bg-blue-600 hover:bg-blue-700 text-white font-medium px-4 py-2 rounded-lg"
      >
        Register Face
      </button>

      {status && (
        <p className="mt-4 text-center text-sm">{status}</p>
      )}
    </div>
  );
}
