import React, { useRef, useEffect, useState } from "react";
import DrawFaceBox from "../components/DrawFaceBox";

export default function Recognition() {
  const videoRef = useRef(null);
  const [faces, setFaces] = useState([]);

  // Start webcam
  useEffect(() => {
    navigator.mediaDevices
      .getUserMedia({ video: true })
      .then((stream) => {
        if (videoRef.current) videoRef.current.srcObject = stream;
      })
      .catch((err) => console.error("Error accessing webcam:", err));
  }, []);

  // Auto recognition loop (always running)
  useEffect(() => {
    const interval = setInterval(() => {
      handleRecognize();
    }, 2000); // every 2s

    return () => clearInterval(interval); // cleanup on unmount
  }, []);

  // Capture frame & send to Flask backend
  const handleRecognize = async () => {
    const video = videoRef.current;
    if (!video || video.readyState !== 4) return;

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0);
    const imgBase64 = canvas.toDataURL("image/jpeg");
    console.log("📸 Captured frame:", imgBase64.substring(0, 50));
    try {
      const res = await fetch("http://localhost:5000/recognize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ image: imgBase64 }),
      });
      const data = await res.json();
      console.log("Backend response:", data);
      if (data.faces) {
        setFaces(data.faces);
      } else {
        setFaces([]);
      }
    } catch (err) {
      console.error("Recognition error:", err);
    }
  };

  return (
    <div className="flex flex-col items-center p-4">
      <h1 className="text-2xl font-bold mb-4 text-gray-800 dark:text-gray-100">
         Live Recognition
      </h1>

      <div className="relative">
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          className="rounded-lg shadow-lg"
        />
        {/* Overlay bounding boxes */}
        <DrawFaceBox faces={faces} videoRef={videoRef} />
      </div>
    </div>
  );
}
