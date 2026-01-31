"""
Take in the audio file captured in main.py and perform analysis using Gemini.
"""
import google.generativeai as genai
import json
import os
import time

def analyze_audio(audio_bytes):
    """
    Analyze audio using Google's Gemini API
    
    Args:
        audio_bytes: Audio data in bytes format (WAV file)
    
    Returns:
        dict: Analysis results with transcription and timing information
    """
    # Get API key from environment variable
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {
            "success": False,
            "error": "API key not found",
            "message": "Set GEMINI_API_KEY environment variable. Example: set GEMINI_API_KEY=your-key-here"
        }
    
    try:
        # Initialize the Generative AI model
        genai.configure(api_key=api_key)
        
        # use gemini 3 pro preview model
        model = genai.GenerativeModel("gemini-3-pro-preview")
        
        print("\n" + "="*80)
        print("GEMINI ANALYSIS REQUEST")
        print("="*80)
        print("Uploading audio file...")
        
        # Upload the audio file
        # Note: audio_bytes should be a file-like object or path
        # If it's raw bytes, we need to save it temporarily
        temp_file_path = "temp_audio.wav"
        with open(temp_file_path, "wb") as f:
            f.write(audio_bytes)
        
        audio_file = genai.upload_file(
            path=temp_file_path,
            mime_type="audio/wav"
        )
        
        print(f"Uploaded file '{audio_file.display_name}' as: {audio_file.name}")
        print(f"Audio file URI: {audio_file.uri}")
        
        # Wait for file to be processed
        print("Waiting for file to be processed...")
        while audio_file.state.name == "PROCESSING":
            time.sleep(1)
            audio_file = genai.get_file(audio_file.name)
        
        if audio_file.state.name == "FAILED":
            raise Exception("File processing failed")
        
        print("File processed successfully. Analyzing with Gemini...")
        
        # Create a prompt for the analysis
        prompt = """Analyze this audio file and provide detailed speech analysis in JSON format.
Word-Level Analysis:
For each word spoken, provide:
- The word itself 
- Whether it's mispronounced (a list of phoneme substitutions, e.g., ["p->b", "t->d"], empty list if pronounced correctly)
- Whether it's a filler word like "um", "uh", "like", "well", "basically", "literally" (true/false)
- Whether it's mumbled (true/false)
Sentence-Level Analysis:
For each sentence, provide:
- The complete sentence text including punctuations
- Word count
- Grammar errors (list any errors found)
- Sentence Structure (e.g., simple, compound, complex)
Summary: 
- Clarity score (0-100) based on pronunciation, mumbling, and filler words
- Fluency score (0-100) based on pace and pauses
- Average speaking rate (words per minute)
- Overall sentiment (positive, negative, neutral)
- Tone (e.g., formal, informal, enthusiastic, conversational)
- Top 1-3 recommendations for improvement followed by a priority number (1 = high, 2 = medium, 3 = low))
Return ONLY a valid JSON object with this exact structure (no markdown, no code blocks):
{
    "words": [
        {
            "word": "example",
            "mispronounced": ["p->b"],
            "filler": false,
            "mumble": false
        }
    ],
    "sentences": [
        {
            "text": "This is an example sentence, this is not good.",
            "word_count": 5,
            "grammar_errors": ["comma splice"],
            "structure": "compound"
        }
    ],
    "summary": {
        "clarity": 85,
        "fluency": 90,
        "average_speaking_rate": 120,
        "sentiment": "neutral",
        "tone": ["conversational", "enthusiastic"],
        "Recommendations": ["Speak more slowly - 1", "Reduce filler words - 2"]
    }
}
"""
        
        # Perform the analysis
        response = model.generate_content([prompt, audio_file])
        raw_response = response.text
        
        print("\n[RAW RESPONSE FROM GEMINI]")
        print(raw_response)
        print("\n" + "="*80)
        
        # Clean up temporary file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        
        # Try to parse JSON - handle markdown code blocks if present
        try:
            # Remove markdown code blocks if present
            json_text = raw_response.strip()
            if json_text.startswith("```json"):
                json_text = json_text.split("```json")[1].split("```")[0].strip()
            elif json_text.startswith("```"):
                json_text = json_text.split("```")[1].split("```")[0].strip()
            
            parsed_data = json.loads(json_text)
            print("\n[PARSED JSON DATA]")
            print(json.dumps(parsed_data, indent=2))
            print("\n" + "="*80)
            
            return {
                "success": True,
                "raw_response": raw_response,
                "data": parsed_data
            }
        except json.JSONDecodeError as e:
            print(f"\n[JSON PARSE ERROR]: {e}")
            print("="*80)
            return {
                "success": False,
                "raw_response": raw_response,
                "parse_error": str(e),
                "message": "Response received but couldn't parse as JSON"
            }
    
    except Exception as e:
        print(f"\n[ERROR]: {e}")
        print("="*80)
        
        # Clean up temporary file if it exists
        if os.path.exists("temp_audio.wav"):
            os.remove("temp_audio.wav")
        
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to analyze audio"
        }


# Alternative function if you want to use the newer genai.Client API
def analyze_audio_with_client(audio_bytes):
    """
    Analyze audio using the newer genai.Client API
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {
            "success": False,
            "error": "API key not found",
            "message": "Set GEMINI_API_KEY environment variable"
        }
    
    try:
        client = genai.Client(api_key=api_key)
        
        # Save bytes to temporary file
        temp_file_path = "temp_audio.wav"
        with open(temp_file_path, "wb") as f:
            f.write(audio_bytes)
        
        # Upload file
        with open(temp_file_path, "rb") as f:
            audio_file = client.files.upload(file=f, mime_type="audio/wav")
        
        print(f"Uploaded: {audio_file.name}")
        
        # Generate content
        response = client.models.generate_content(
            model="gemini-1.5-pro",
            contents=[
                "Analyze this audio and provide word-level transcription with timing in JSON format.",
                audio_file
            ]
        )
        
        # Clean up
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        
        return {
            "success": True,
            "raw_response": response.text,
            "data": response.text
        }
        
    except Exception as e:
        if os.path.exists("temp_audio.wav"):
            os.remove("temp_audio.wav")
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to analyze audio"
        }