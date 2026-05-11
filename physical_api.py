import os
import json
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

OUTPUT_DIR = "outputs"


def read_json(path):
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return None


@app.get("/latest")
def latest_result():
    return {
        "payload": read_json(os.path.join(OUTPUT_DIR, "qamposer_payload.json")),
        "backend_result": read_json(os.path.join(OUTPUT_DIR, "qamposer_backend_result.json")),
        "images": {
            "circuit": "http://localhost:5050/image/circuit.png",
            "bloch": "http://localhost:5050/image/bloch_sphere.png",
            "annotated": "http://localhost:5050/image/annotated_detection.png",
        }
    }


@app.get("/image/{filename}")
def get_image(filename: str):
    path = os.path.join(OUTPUT_DIR, filename)
    if os.path.exists(path):
        return FileResponse(path)
    return {"error": "Image not found"}