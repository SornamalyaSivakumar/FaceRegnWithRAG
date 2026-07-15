import os
import base64
import numpy as np
import logging
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

import face_recognition
import cv2

from pymongo import MongoClient

import faiss
import pickle

# Google Vertex AI + LangChains
from vertexai.language_models import TextGenerationModel
from langchain.vectorstores import FAISS
from langchain_google_vertexai import VertexAIEmbeddings, VertexAI
from langchain.embeddings import CohereEmbeddings
from langchain.prompts import PromptTemplate
from langchain.chains import RetrievalQA

# Load .env variables
path = "E:/M.Sc.CYBER SECURITY/Semester VII/FaceRegRAG/backend-python/.env"
dotenv_loaded = load_dotenv(dotenv_path=path)  # returns True if successful
print("dotenv loaded?", dotenv_loaded)
MONGO_URI = os.environ.get("MONGO_URI")
print("Mongo URI ",MONGO_URI)
DB_NAME = os.environ.get("DB_NAME")
print("DB name ",DB_NAME)
GOOGLE_APPLICATION_CREDENTIALS = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
COHERE_API_KEY = os.environ.get("COHERE_API_KEY")

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})
logging.basicConfig(level=logging.INFO)

# -----------------------------
# MongoDB connection
# -----------------------------
try:
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    faces_collection = db["faces"]
    logs_collection = db["logs"]
    logging.info("Connected to MongoDB successfully.")
except Exception as e:
    logging.error(f"MongoDB connection failed: {str(e)}")
    raise e

# -----------------------------
# Load FAISS index
try:
    embeddings = CohereEmbeddings(cohere_api_key=COHERE_API_KEY)
    if os.path.exists("faiss_index"):
        vectorstore = FAISS.load_local("faiss_index", embeddings, allow_dangerous_deserialization=True)
        logging.info("✅ Loaded existing FAISS index.")
    else:
        vectorstore = None
        logging.info("ℹ️ No FAISS index found. A new one will be created on first save.")
except Exception as e:
    logging.error(f"❌ Gemini/FAISS init failed: {str(e)}")
    embeddings = None
    vectorstore = None
# Helper functions
# -----------------------------
def decode_image(base64_str):
    """
    Decode base64 string to OpenCV RGB image.
    Handles padding issues.
    """
    try:
        if "," in base64_str:
            _, base64_str = base64_str.split(",", 1)
        # Fix padding
        missing_padding = len(base64_str) % 4
        if missing_padding:
            base64_str += "=" * (4 - missing_padding)
        image_bytes = base64.b64decode(base64_str)
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is not None:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        return img
    except Exception as e:
        logging.error(f"decode_image error: {str(e)}")
        return None

def is_duplicate_face(new_encoding, threshold=0.6):
    """
    Check if a face encoding already exists in DB.
    Returns the name if duplicate found, else None.
    """
    try:
        all_faces = faces_collection.find({}, {"encoding": 1, "name": 1})
        for face in all_faces:
            stored_encoding = np.array(face["encoding"])
            match = face_recognition.compare_faces([stored_encoding], new_encoding, tolerance=threshold)
            if match[0]:
                return face["name"]
        return None
    except Exception as e:
        logging.error(f"is_duplicate_face error: {str(e)}")
        return None

# -----------------------------
# Routes
# -----------------------------
@app.route("/register", methods=["POST"])
def register_face():
    try:
        data = request.get_json()
        name = data.get("name")
        img_b64 = data.get("image")

        if not name or not img_b64:
            return jsonify({"success": False, "error": "Name and image are required"}), 400

        # Decode base64 → RGB image
        image = decode_image(img_b64)
        if image is None:
            return jsonify({"success": False, "error": "Invalid image data"}), 400

        # Optional: resize large images for faster processing
        max_width = 800
        if image.shape[1] > max_width:
            scale = max_width / image.shape[1]
            new_size = (max_width, int(image.shape[0] * scale))
            image = cv2.resize(image, new_size)

        # Get face encodings
        encodings = face_recognition.face_encodings(image)
        if len(encodings) == 0:
            return jsonify({"success": False, "error": "No face detected"}), 400

        encoding = encodings[0]

        # Check for duplicate face
        duplicate = is_duplicate_face(encoding)
        if duplicate:
            return jsonify({"success": False, "error": f"This face is already registered as '{duplicate}'"}), 400

        # Save in MongoDB
        timestamp = datetime.utcnow().isoformat()
        faces_collection.insert_one({
            "name": name,
            "encoding": encoding.tolist(),
            "timestamp": timestamp
        })
        logs_collection.insert_one({
            "event": "face_registered",
            "person_name": name,
            "timestamp": timestamp
        })
        fact = f"{name} was registered at {timestamp}."
        vectorstore.add_texts([fact])
        vectorstore.save_local("faiss_index")

        logging.info(f"Registered {name} at {timestamp}")
        return jsonify({"success": True, "message": "Face registered successfully", "name": name, "timestamp": timestamp})

    except Exception as e:
        logging.error(str(e))
        print(str(e))
        return jsonify({"success": False, "error": str(e)}), 500
    
@app.route("/recognize", methods=["POST"])
def recognize_faces():
    try:
        data = request.get_json()
        img_b64 = data.get("image")

        if not img_b64:
            return jsonify({"error": "Image is required"}), 400

        image = decode_image(img_b64)
        face_locations = face_recognition.face_locations(image)
        face_encodings = face_recognition.face_encodings(image, face_locations)

        if len(face_encodings) == 0:
            return jsonify({"error": "No faces detected"}), 400

        all_faces = list(faces_collection.find({}, {"name": 1, "encoding": 1}))
        if not all_faces:
            return jsonify({"error": "No registered faces"}), 400

        results = []
        for (face_encoding, face_location) in zip(face_encodings, face_locations):
            matches = []
            for face in all_faces:
                stored_encoding = np.array(face["encoding"])
                match = face_recognition.compare_faces([stored_encoding], face_encoding, tolerance=0.6)
                distance = face_recognition.face_distance([stored_encoding], face_encoding)[0]
                if match[0]:
                    matches.append({"name": face["name"], "distance": float(distance)})

            if matches:
                best_match = min(matches, key=lambda x: x["distance"])
                recognized_name = best_match["name"]
                confidence = 1 - best_match["distance"]

                # Log recognition
                timestamp = datetime.utcnow().isoformat()
                logs_collection.insert_one({
                    "event": "face_recognized",
                    "person_name": recognized_name,
                    "timestamp": timestamp
                })
                
                results.append({
                    "name": recognized_name,
                    "confidence": round(confidence, 2),
                    "location": {
                        "top": face_location[0],
                        "right": face_location[1],
                        "bottom": face_location[2],
                        "left": face_location[3]
                    }
                })
                fact = f"{recognized_name} was recognized on {timestamp}."
                vectorstore.add_texts([fact])
                vectorstore.save_local("faiss_index")
            else:
                results.append({
                    "name": "Unknown",
                    "confidence": 0,
                    "location": {
                        "top": face_location[0],
                        "right": face_location[1],
                        "bottom": face_location[2],
                        "left": face_location[3]
                    }
                })

        return jsonify({"faces": results})

    except Exception as e:
        logging.error(str(e))
        return jsonify({"error": str(e)}), 500

@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json()
        query = data.get("query")

        if not query:
            return jsonify({"error": "Query is required"}), 400

        # 🔹 Load FAISS index here
        if os.path.exists("faiss_index"):
            vectorstore = FAISS.load_local(
                "faiss_index", embeddings, allow_dangerous_deserialization=True
            )
        else:
            return jsonify({"error": "No knowledge base yet"}), 400

        retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

        # Setup Vertex AI LLM
        llm = TextGenerationModel.from_pretrained("gemini-1.5-pro")

        qa = RetrievalQA.from_chain_type(
            llm=llm,
            retriever=retriever,
            chain_type="stuff"
        )

        response = qa.run(query)

        # Log chat
        timestamp = datetime.utcnow().isoformat()
        logs_collection.insert_one({
            "event": "chat_query",
            "query": query,
            "response": response,
            "timestamp": timestamp
        })

        return jsonify({"response": response, "timestamp": timestamp})

    except Exception as e:
        logging.error(str(e))
        return jsonify({"error": str(e)}), 500



# -----------------------------
# Run server
# -----------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
