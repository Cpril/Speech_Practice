"""
Module for practice modes and configurations
"""

PRACTICE_MODES = {
    "elevator_pitch": {
        "name": "🏢 Elevator Pitch",
        "description": "30-60 second pitch to sell an idea",
        "target_duration": 60,
        "min_duration": 30,
        "max_duration": 90,
        "goals": {
            "filler_pct": 2.0,
            "wpm_min": 120,
            "wpm_max": 150,
            "clarity_min": 80
        },
        "tips": [
            "Start with a hook to grab attention",
            "Clearly state the problem you're solving",
            "End with a clear call to action",
            "Practice without notes for authenticity"
        ]
    },
    "presentation": {
        "name": "📊 Presentation",
        "description": "3-10 minute formal presentation",
        "target_duration": 300,
        "min_duration": 180,
        "max_duration": 600,
        "goals": {
            "filler_pct": 3.0,
            "wpm_min": 110,
            "wpm_max": 140,
            "clarity_min": 85
        },
        "tips": [
            "Structure with clear introduction, body, and conclusion",
            "Use transitions between main points",
            "Pace yourself - don't rush",
            "Practice your opening and closing"
        ]
    },
    "impromptu": {
        "name": "💭 Impromptu Speech",
        "description": "1-2 minute speech on random topic",
        "target_duration": 90,
        "min_duration": 60,
        "max_duration": 120,
        "goals": {
            "filler_pct": 5.0,
            "wpm_min": 100,
            "wpm_max": 160,
            "clarity_min": 70
        },
        "tips": [
            "Take 5-10 seconds to organize your thoughts",
            "Use a simple structure: Point, Reason, Example",
            "It's okay to pause and think",
            "Practice thinking on your feet"
        ]
    },
    
    "storytelling": {
        "name": "📖 Storytelling",
        "description": "Tell an engaging story or anecdote",
        "target_duration": 180,
        "min_duration": 120,
        "max_duration": 300,
        "goals": {
            "filler_pct": 4.0,
            "wpm_min": 100,
            "wpm_max": 150,
            "clarity_min": 75
        },
        "tips": [
            "Set the scene with vivid details",
            "Build tension or interest",
            "Include dialogue when relevant",
            "End with a clear conclusion or lesson"
        ]
    },
    "debate": {
        "name": "⚖️ Debate",
        "description": "Present a persuasive argument",
        "target_duration": 180,
        "min_duration": 120,
        "max_duration": 240,
        "goals": {
            "filler_pct": 2.5,
            "wpm_min": 120,
            "wpm_max": 150,
            "clarity_min": 85
        },
        "tips": [
            "State your position clearly upfront",
            "Support with evidence and examples",
            "Address potential counterarguments",
            "Use strong, confident language"
        ]
    },
    "free_practice": {
        "name": "🎤 Free Practice",
        "description": "Practice without constraints",
        "target_duration": 120,
        "min_duration": 30,
        "max_duration": 600,
        "goals": {
            "filler_pct": 5.0,
            "wpm_min": 80,
            "wpm_max": 180,
            "clarity_min": 60
        },
        "tips": [
            "Focus on one improvement area",
            "Experiment with different styles",
            "Don't worry about perfection",
            "Build your confidence"
        ]
    }
}

# Impromptu topics
IMPROMPTU_TOPICS = [
    "The importance of failure in success",
    "Technology and human connection",
    "My favorite childhood memory",
    "If I could change one thing about the world",
    "The best advice I ever received",
    "What makes a great leader",
    "The role of education in society",
    "Work-life balance in the modern world",
    "The impact of social media",
    "A skill everyone should learn",
    "The meaning of success",
    "Climate change and individual responsibility",
    "The power of kindness",
    "Innovation vs. tradition",
    "What I'm most passionate about"
]

def get_practice_mode(mode_id):
    """Get practice mode configuration by ID"""
    return PRACTICE_MODES.get(mode_id)

def get_random_topic(mode_id):
    """Get a random topic for practice"""
    import random
    
    if mode_id == "impromptu":
        return random.choice(IMPROMPTU_TOPICS)
    else:
        return None

def evaluate_performance(mode_config, actual_metrics):
    """
    Evaluate performance against mode goals
    
    Args:
        mode_config: Practice mode configuration
        actual_metrics: Dict with actual performance metrics
    
    Returns:
        dict: Evaluation results
    """
    goals = mode_config["goals"]
    results = {}
    
    # Check filler percentage
    if "filler_pct" in actual_metrics:
        target = goals.get("filler_pct", 5.0)
        actual = actual_metrics["filler_pct"]
        results["filler_pct"] = {
            "target": target,
            "actual": actual,
            "met": actual <= target,
            "label": "Filler Words"
        }
    
    # Check WPM
    if "wpm" in actual_metrics:
        wpm_min = goals.get("wpm_min", 0)
        wpm_max = goals.get("wpm_max", 200)
        actual = actual_metrics["wpm"]
        results["wpm"] = {
            "target_min": wpm_min,
            "target_max": wpm_max,
            "actual": actual,
            "met": wpm_min <= actual <= wpm_max,
            "label": "Speaking Pace"
        }
    
    # Check clarity
    if "clarity_score" in actual_metrics:
        target = goals.get("clarity_min", 70)
        actual = actual_metrics["clarity_score"]
        results["clarity"] = {
            "target": target,
            "actual": actual,
            "met": actual >= target,
            "label": "Clarity Score"
        }
    
    # Check duration
    if "duration" in actual_metrics:
        target = mode_config.get("target_duration", 120)
        min_duration = mode_config.get("min_duration", 30)
        max_duration = mode_config.get("max_duration", 600)
        actual = actual_metrics["duration"]
        results["duration"] = {
            "target": target,
            "target_min": min_duration,
            "target_max": max_duration,
            "actual": actual,
            "met": min_duration <= actual <= max_duration,
            "label": "Duration"
        }
    
    # Calculate overall success
    goals_met = sum(1 for r in results.values() if r["met"])
    total_goals = len(results)
    results["overall"] = {
        "goals_met": goals_met,
        "total_goals": total_goals,
        "success_rate": (goals_met / total_goals * 100) if total_goals > 0 else 0
    }
    
    return results