import os
import time
import json
from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

app = Flask(__name__, static_folder=".", static_url_path="")

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
ANALYSIS_PROMPT = """\
Analyze this audio file and provide detailed speech analysis. \
Return ONLY valid JSON (no markdown, no code blocks) with this exact structure:
{
  "words": [{ "word":"example", "mispronounced":[], "filler":false, "mumble":false }],
  "sentences": [{ "text":"Full sentence text.", "word_count":4, "grammar_errors":[], \
"structure":"simple", "starting_word_type":"noun", "clarity_issues":[] }],
  "summary": {
    "clarity_score": 85,
    "fluency_score": 78,
    "average_speaking_rate": 130,
    "sentiment": "positive",
    "tone": ["professional"],
    "Recommendations": [\
"Reduce filler words - focus on pausing instead - 1", \
"Improve pronunciation of technical terms - 2", \
"Vary sentence structure more - 3"]
  }
}
"""

@app.route("/")
def index():
    return send_from_directory(".", "index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        audio_file = request.files.get("audio")
        if not audio_file:
            return jsonify({"success": False, "error": "No audio file"}), 400

        audio_bytes = audio_file.read()
        temp_file_path = "temp_audio.webm"
        with open(temp_file_path, "wb") as f:
            f.write(audio_bytes)

        uploaded_file = genai.upload_file(
            path=temp_file_path,
            mime_type="audio/webm"
        )

        while uploaded_file.state.name == "PROCESSING":
            time.sleep(1)
            uploaded_file = genai.get_file(uploaded_file.name)

        if uploaded_file.state.name == "FAILED":
            return jsonify({"success": False, "error": "File processing failed"}), 502
        model = genai.GenerativeModel("gemini-3-pro-preview")
        response = model.generate_content([ANALYSIS_PROMPT, uploaded_file])

        # Attempt to parse JSON safely
        raw_text = response.text.strip()
        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError:
            # If Gemini returns extra text, try to extract JSON block
            import re
            match = re.search(r'({.*})', raw_text, re.DOTALL)
            if match:
                parsed = json.loads(match.group(1))
            else:
                return jsonify({"success": False, "error": "Could not parse JSON from Gemini", "raw": raw_text}), 502

        return jsonify({"success": True, "data": parsed}), 200
    

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500




if __name__ == "__main__":
    print("Starting Speech Trainer server on http://localhost:5000")
    app.run(host="0.0.0.0", port=5000)

