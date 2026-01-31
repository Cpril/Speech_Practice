"""
Module for storing and retrieving recording history
"""
import json
import os
from datetime import datetime
from pathlib import Path

# Directory for storing data
DATA_DIR = Path("data")
HISTORY_FILE = DATA_DIR / "recording_history.json"
AUDIO_DIR = DATA_DIR / "recordings"

def init_storage():
    """Initialize storage directories"""
    DATA_DIR.mkdir(exist_ok=True)
    AUDIO_DIR.mkdir(exist_ok=True)
    
    if not HISTORY_FILE.exists():
        with open(HISTORY_FILE, 'w') as f:
            json.dump([], f)

def save_recording(analysis_result, audio_bytes, duration):
    """
    Save recording analysis and audio file
    
    Args:
        analysis_result: Analysis result from Gemini
        audio_bytes: Audio data in bytes
        duration: Recording duration in seconds
    
    Returns:
        str: Recording ID
    """
    init_storage()
    
    # Generate unique ID
    recording_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Save audio file
    audio_path = AUDIO_DIR / f"{recording_id}.wav"
    with open(audio_path, 'wb') as f:
        f.write(audio_bytes)
    
    # Extract key metrics from analysis
    data = analysis_result.get("data", {})
    words = data.get("words", [])
    sentences = data.get("sentences", [])
    summary = data.get("summary", {})
    
    # Calculate metrics
    total_words = len(words)
    total_sentences = len(sentences)
    filler_count = sum(1 for w in words if w.get("filler", False))
    mispronounced_count = sum(1 for w in words if len(w.get("mispronounced", [])) > 0)
    mumbled_count = sum(1 for w in words if w.get("mumble", False))
    
    filler_pct = (filler_count / total_words * 100) if total_words > 0 else 0
    mispronounced_pct = (mispronounced_count / total_words * 100) if total_words > 0 else 0
    mumbled_pct = (mumbled_count / total_words * 100) if total_words > 0 else 0
    
    # Grammar errors
    grammar_errors = []
    for s in sentences:
        grammar_errors.extend(s.get("grammar_errors", []))
    
    # Create entry
    entry = {
        "id": recording_id,
        "timestamp": datetime.now().isoformat(),
        "duration": duration,
        "audio_file": str(audio_path),
        "metrics": {
            "total_words": total_words,
            "total_sentences": total_sentences,
            "filler_count": filler_count,
            "filler_pct": round(filler_pct, 2),
            "mispronounced_count": mispronounced_count,
            "mispronounced_pct": round(mispronounced_pct, 2),
            "mumbled_count": mumbled_count,
            "mumbled_pct": round(mumbled_pct, 2),
            "wpm": summary.get("average_speaking_rate", 0),
            "grammar_error_count": len(grammar_errors),
            "avg_sentence_length": summary.get("average_sentence_length", 0)
        },
        "scores": {
            "clarity": summary.get("clarity", 0),
            "fluency": summary.get("fluency", 0)
        },
        "sentiment": summary.get("sentiment", "N/A"),
        "tone": summary.get("tone", []),
        "recommendations": summary.get("Recommendations", []),
        # "full_analysis": analysis_result
    }
    
    # Load history
    with open(HISTORY_FILE, 'r') as f:
        history = json.load(f)
    
    # Add new entry
    history.append(entry)
    
    # Save updated history
    with open(HISTORY_FILE, 'w') as f:
        json.dump(history, f, indent=2)
    
    return recording_id

def load_history():
    """
    Load all recording history
    
    Returns:
        list: List of recording entries
    """
    init_storage()
    
    try:
        with open(HISTORY_FILE, 'r') as f:
            history = json.load(f)
        return history
    except:
        return []

def get_recording(recording_id):
    """
    Get a specific recording by ID
    
    Args:
        recording_id: Recording ID
    
    Returns:
        dict: Recording entry or None
    """
    history = load_history()
    for entry in history:
        if entry["id"] == recording_id:
            return entry
    return None

def delete_recording(recording_id):
    """
    Delete a recording
    
    Args:
        recording_id: Recording ID
    
    Returns:
        bool: True if deleted, False otherwise
    """
    history = load_history()
    
    # Find and remove entry
    new_history = [e for e in history if e["id"] != recording_id]
    
    if len(new_history) == len(history):
        return False  # Recording not found
    
    # Delete audio file
    entry = get_recording(recording_id)
    if entry and os.path.exists(entry["audio_file"]):
        os.remove(entry["audio_file"])
    
    # Save updated history
    with open(HISTORY_FILE, 'w') as f:
        json.dump(new_history, f, indent=2)
    
    return True

def get_statistics():
    """
    Get overall statistics across all recordings
    
    Returns:
        dict: Statistics
    """
    history = load_history()
    
    if not history:
        return None
    
    total_recordings = len(history)
    total_duration = sum(e["duration"] for e in history)
    
    # Average metrics
    avg_filler_pct = sum(e["metrics"]["filler_pct"] for e in history) / total_recordings
    avg_mispronounced_pct = sum(e["metrics"]["mispronounced_pct"] for e in history) / total_recordings
    avg_mumbled_pct = sum(e["metrics"]["mumbled_pct"] for e in history) / total_recordings
    avg_wpm = sum(e["metrics"]["wpm"] for e in history) / total_recordings
    
    # Get scores if available
    clarity_scores = [e["scores"].get("clarity", 0) for e in history if e.get("scores")]
    fluency_scores = [e["scores"].get("fluency", 0) for e in history if e.get("scores")]
    
    avg_clarity = sum(clarity_scores) / len(clarity_scores) if clarity_scores else 0
    avg_fluency = sum(fluency_scores) / len(fluency_scores) if fluency_scores else 0
    
    return {
        "total_recordings": total_recordings,
        "total_duration": total_duration,
        "avg_filler_pct": round(avg_filler_pct, 2),
        "avg_mispronounced_pct": round(avg_mispronounced_pct, 2),
        "avg_mumbled_pct": round(avg_mumbled_pct, 2),
        "avg_wpm": round(avg_wpm, 1),
        "avg_clarity": round(avg_clarity, 1),
        "avg_fluency": round(avg_fluency, 1)
    }