from fastapi import FastAPI
from pydantic import BaseModel
from transformers import pipeline

app = FastAPI()

# Loaded once at startup, not on every request
classifier = pipeline("sentiment-analysis")

class TextInput(BaseModel):
    text: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/predict")
def predict(payload: TextInput):
    result = classifier(payload.text)[0]
    return {
        "text": payload.text,
        "label": result["label"],
        "score": round(result["score"], 4)
    }