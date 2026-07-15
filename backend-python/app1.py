"""
@app.route("/register", methods=["POST"])
def register_face():
    try:
        data = request.get_json()
        name = data.get("name")
        img_b64 = data.get("image")

        if not name or not img_b64:
            return jsonify({"error": "Name and image are required"}), 400

        image = decode_image(img_b64)
        encodings = face_recognition.face_encodings(image)
        if len(encodings) == 0:
            return jsonify({"error": "No face detected"}), 400

        encoding = encodings[0]

        # Uniqueness check
        duplicate = is_duplicate_face(encoding)
        if duplicate:
            return jsonify({"error": f"This face is already registered as '{duplicate}'"}), 400

        # Save to MongoDB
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
        return jsonify({"message": "Face registered successfully", "name": name, "timestamp": timestamp})

    except Exception as e:
        logging.error(str(e))
        return jsonify({"error": str(e)}), 500"""
import os
import base64
import numpy as np
import logging
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from numpy.linalg import norm

import face_recognition
import cv2

from pymongo import MongoClient

import faiss
import pickle
import traceback
# Google Vertex AI + LangChains
from langchain_community.vectorstores import FAISS
from langchain.chains import RetrievalQA
from langchain_huggingface import HuggingFaceEndpoint , HuggingFaceEmbeddings
from langchain.llms import HuggingFaceHub
from langchain_ollama import OllamaLLM

path = "E:/M.Sc.CYBER SECURITY/Semester VII/FaceRegRAG/backend-python/.env"
dotenv_loaded = load_dotenv(dotenv_path=path)  # returns True if successful
print("dotenv loaded?", dotenv_loaded)
MONGO_URI = os.environ.get("MONGO_URI")
print("Mongo URI ",MONGO_URI)
DB_NAME = os.environ.get("DB_NAME")
print("DB name ",DB_NAME)
GOOGLE_APPLICATION_CREDENTIALS = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
COHERE_API_KEY = os.environ.get("COHERE_API_KEY")
HUGGINGFACEHUB_API_TOKEN = os.environ.get("HUGGING_FACE_TOKEN")
print("Hugging face token",HUGGINGFACEHUB_API_TOKEN)

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})
logging.basicConfig(level=logging.INFO)

try:
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    faces_collection = db["faces"]
    logs_collection = db["logs"]
    logging.info("Connected to MongoDB successfully.")
except Exception as e:
    logging.error(f"MongoDB connection failed: {str(e)}")
    raise e

try:
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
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

def is_duplicate_face(new_encoding, threshold=0.45):
    """
    Check if a face encoding already exists in DB.
    Returns the name if duplicate found, else None.
    """
    try:
        all_faces = faces_collection.find({}, {"encoding": 1, "name": 1})
        for face in all_faces:
            stored_encoding = np.array(face["encoding"])
            match = face_recognition.compare_faces([stored_encoding], new_encoding, tolerance=threshold)
            distance = norm(stored_encoding - new_encoding)
            if distance < threshold:  # stricter check
                return face["name"]
        return None
    except Exception as e:
        logging.error(f"is_duplicate_face error: {str(e)}")
        return None

@app.route("/register", methods=["POST"])
def register_face():
    try:
        data = request.get_json()
        logging.info(f"📩 Received register request: {data}")   # DEBUG

        name = data.get("name")
        img_b64 = data.get("image")

        if not name or not img_b64:
            logging.error("❌ Missing name or image")
            return jsonify({"success": False, "error": "Name and image are required"}), 400

        image = decode_image(img_b64)
        if image is None:
            logging.error("❌ Invalid base64 image")
            return jsonify({"success": False, "error": "Invalid image data"}), 400

        encodings = face_recognition.face_encodings(image)
        if len(encodings) == 0:
            logging.error("❌ No face detected in image")
            return jsonify({"success": False, "error": "No face detected"}), 400

        encoding = encodings[0]

        duplicate = is_duplicate_face(encoding)
        if duplicate:
            logging.warning(f"⚠️ Duplicate face detected: {duplicate}")
            return jsonify({"success": False, "error": f"This face is already registered as '{duplicate}'"}), 400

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

        # Update FAISS safely
        fact = f"{name} was registered at {timestamp}."
        global vectorstore
        if vectorstore is None:
            if embeddings is None:
                logging.error("❌ Embeddings is None. Check COHERE_API_KEY")
                return jsonify({"error": "Embeddings not initialized"}), 500
            vectorstore = FAISS.from_texts([fact], embeddings)
        else:
            vectorstore.add_texts([fact])
        vectorstore.save_local("faiss_index")

        logging.info(f"✅ Registered {name} at {timestamp}")
        return jsonify({"success": True, "message": "Face registered successfully", "name": name, "timestamp": timestamp})

    except Exception as e:
        logging.exception("Exception in /register")  # Prints full stack trace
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

                # Update FAISS index safely
                fact = f"{recognized_name} was recognized on {timestamp}."
                global vectorstore
                if vectorstore is None:
                    vectorstore = FAISS.from_texts([fact], embeddings)
                else:
                    vectorstore.add_texts([fact])
                vectorstore.save_local("faiss_index")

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
        print("❌ Recognition error:", str(e))
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json()
        query = data.get("query")

        if not query:
            return jsonify({"error": "Query is required"}), 400

        # 🔹 Load FAISS index
        if os.path.exists("faiss_index"):
            vectorstore = FAISS.load_local(
                "faiss_index", embeddings, allow_dangerous_deserialization=True
            )
        else:
            return jsonify({"error": "No knowledge base yet"}), 400

        retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

        #  Use HuggingFaceEndpoint (new class)
        """
        llm = HuggingFaceEndpoint(
            repo_id="google/flan-t5-base",
            max_new_tokens=256,
            temperature=0.7,
            task="text2text-generation",
            huggingfacehub_api_token=HUGGINGFACEHUB_API_TOKEN,
            provider="hf-inference"
        )"""
        '''
        from transformers import pipeline
        from langchain_community.llms import HuggingFacePipeline

        pipe = pipeline(
        "text2text-generation",     
        model="google/flan-t5-large",
        max_length=256,
        temperature=0.7
        )

        llm = HuggingFacePipeline(pipeline=pipe)'''
        llm = OllamaLLM(model="llama2")

        qa = RetrievalQA.from_chain_type(
            llm=llm,
            retriever=retriever,
            chain_type="stuff"
        )

        response = qa.invoke({"query": query})
        answer = response.get("result", response.get("text", "No reply generated"))

        # 🔹 Log chat
        timestamp = datetime.utcnow().isoformat()
        logs_collection.insert_one({
            "event": "chat_query",
            "query": query,
            "response": answer,
            "timestamp": timestamp
        })

        return jsonify({"response": answer, "timestamp": timestamp})

    except Exception as e:
        logging.error(str(e))
        logging.error(traceback.format_exc())
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)