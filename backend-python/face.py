from langchain.vectorstores import FAISS
from langchain.embeddings import HuggingFaceEmbeddings
import os

# Create embeddings (all-MiniLM-L6-v2 is small + free)
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

# Example documents
texts = ["Hello world", "My first fact"]
vectorstore = FAISS.from_texts(texts, embeddings)

# Save FAISS index locally
vectorstore.save_local("faiss_index")


'''# face.py
from huggingface_hub import InferenceClient

HF_TOKEN = os.getenv("HF_TOKEN")

# ✅ Initialize client with a model
client = InferenceClient(
    model="google/flan-t5-small",
    token=HF_TOKEN
)

# ✅ Simple test prompt
prompt = "Translate this to French: Hello, how are you?"

response = client.text_generation(prompt, max_new_tokens=50,do_sample=True,temperature=0.7)

print("Response:", response)'''
