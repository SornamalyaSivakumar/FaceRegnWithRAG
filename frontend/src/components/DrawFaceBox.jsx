import React, { useEffect, useRef } from "react";

export default function DrawFaceBox({ faces, videoRef }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const video = videoRef.current;
    if (!canvas || !video) return;

    const ctx = canvas.getContext("2d");

    // Match canvas size to video size
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    // Clear old drawings
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (!faces || faces.length === 0) return;

    faces.forEach((face) => {
      const { top, right, bottom, left } = face.location;
      const name = face.name;
      const confidence = (face.confidence * 100).toFixed(1);

      // Scale (in case coords differ from video resolution)
      const scaleX = canvas.width / video.videoWidth;
      const scaleY = canvas.height / video.videoHeight;

      const x = left * scaleX;
      const y = top * scaleY;
      const width = (right - left) * scaleX;
      const height = (bottom - top) * scaleY;

      // Draw bounding box
      ctx.strokeStyle = name === "Unknown" ? "red" : "lime";
      ctx.lineWidth = 3;
      ctx.strokeRect(x, y, width, height);

      // Draw background for label
      ctx.fillStyle = name === "Unknown" ? "red" : "lime";
      ctx.font = "16px Arial";
      const label = `${name} (${confidence}%)`;
      const textWidth = ctx.measureText(label).width;
      ctx.fillRect(x, y - 20, textWidth + 8, 20);

      // Draw label text
      ctx.fillStyle = "black";
      ctx.fillText(label, x + 4, y - 5);
    });
  }, [faces, videoRef]);

  return (
    <canvas
      ref={canvasRef}
      className="absolute top-0 left-0 w-full h-full"
    />
  );
}
