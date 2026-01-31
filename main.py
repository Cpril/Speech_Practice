import streamlit as st
import numpy as np
import scipy.io.wavfile as wavfile
from io import BytesIO
import time
from datetime import datetime
from analysis import analyze_audio
from storage import save_recording, load_history, delete_recording, get_statistics
from visualization import (
    create_progress_chart, 
    create_metrics_comparison,
    create_error_distribution,
    create_improvement_summary
)
from practice_modes import (
    PRACTICE_MODES,
    get_practice_mode,
    get_random_topic,
    evaluate_performance
)
try:
    from audio_recorder_streamlit import audio_recorder
    AUDIO_AVAILABLE = True
except ModuleNotFoundError:
    AUDIO_AVAILABLE = False

st.set_page_config(page_title="Speech Trainer", page_icon="🎮", layout="wide")

# Custom CSS for gaming UI
st.markdown("""
<style>
    /* Gaming-style header */
    .main-header {
        background: linear-gradient(135deg, #0a9396 0%, #94d2bd 100%);
        padding: 20px;
        border-radius: 15px;
        text-align: center;
        margin-bottom: 20px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }
    
    /* Goal card */
    .goal-card {
        background: linear-gradient(135deg, #e9d8a6 0%, #ee9b00 100%);
        padding: 20px;
        border-radius: 15px;
        margin: 10px 0;
        box-shadow: 0 4px 10px rgba(0,0,0,0.2);
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state

if 'audio_bytes' not in st.session_state:
    st.session_state.audio_bytes = None
if 'practice_mode' not in st.session_state:
    st.session_state.practice_mode = None
if 'practice_topic' not in st.session_state:
    st.session_state.practice_topic = None
if 'show_analysis' not in st.session_state:
    st.session_state.show_analysis = False
if 'total_xp' not in st.session_state:
    history = load_history()
    st.session_state.total_xp = len(history) * 100
if 'session_id' not in st.session_state:
    st.session_state.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")

# Main header
st.markdown("""
<div class="main-header">
    <h1>🎮 SPEECH TRAINER 🎮</h1>
    <p style="color: white; font-size: 18px;">Level Up Your Public Speaking Skills</p>
</div>
""", unsafe_allow_html=True)

# XP and Level Display
history = load_history()
# Filter history by current session
session_history = [h for h in history if h.get("session_id") == st.session_state.session_id]
total_recordings = len(session_history)
level = (total_recordings // 5) + 1
xp_in_level = (total_recordings % 5) * 100
xp_needed = 500

# Create tabs
practice_tab, history_tab, progress_tab = st.tabs([
    "🎯 PRACTICE", 
    "📚 HISTORY", 
    "📈 STATS"
])

# ==================== PRACTICE TAB ====================
with practice_tab:
    
    # Mode Selection
    if not st.session_state.practice_mode:
        st.header("SELECT YOUR CHALLENGE")
        
        # New session button
        if st.button("🔄 Start New Session (Clear History)", type="secondary"):
            # Create new session ID
            st.session_state.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
            st.rerun()
        
        # Mode selection grid
        mode_keys = list(PRACTICE_MODES.keys())
        cols = st.columns(3)
        
        for idx, mode_id in enumerate(mode_keys):
            mode = PRACTICE_MODES[mode_id]
            with cols[idx % 3]:
                # Count attempts for this mode in current session
                mode_history = [h for h in session_history if h.get("practice_mode") == mode_id]
                
                if st.button(
                    f"**{mode['name']}**\n\n{mode['description']}", 
                    key=f"mode_{mode_id}",
                    use_container_width=True,
                    type="primary"
                ):
                    st.session_state.practice_mode = mode_id
                    topic = get_random_topic(mode_id)
                    if topic:
                        st.session_state.practice_topic = topic
                    st.session_state.show_analysis = False
                    # Reset impromptu-specific states
                    st.session_state.topic_revealed = False
                    st.session_state.prep_timer_active = False
                    st.session_state.prep_start_time = None
                    st.session_state.prep_time_remaining = 30
                    st.rerun()
    
    # Practice Mode Selected - Show Mission Briefing
    else:
        mode_config = get_practice_mode(st.session_state.practice_mode)
        
        # Back button
        if st.button("⬅️ Change Mode"):
            st.session_state.practice_mode = None
            st.session_state.practice_topic = None
            st.session_state.audio_bytes = None
            st.session_state.show_analysis = False
            st.session_state.topic_revealed = False
            st.session_state.prep_timer_active = False
            st.session_state.prep_start_time = None
            st.rerun()
        
        st.header(f"MODE: {mode_config['name']}")
        
        # Mission briefing
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Goals
            st.markdown("### Targets")
            goals = mode_config["goals"]
            
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, #e9d8a6 100%); padding: 20px; border-radius: 15px; color: white;">
                <h4>⏱️ Duration: {mode_config['min_duration']}-{mode_config['max_duration']}s</h4>
                <h4>🗣️ Filler Words: ≤ {goals['filler_pct']}%</h4>
                <h4>⚡ Speaking Pace: {goals['wpm_min']}-{goals['wpm_max']} WPM</h4>
                <h4>💎 Clarity Score: ≥ {goals.get('clarity_min', 70)}/100</h4>
            </div>
            """, unsafe_allow_html=True)

            # Topic display
            if st.session_state.practice_topic:
                st.markdown("### Your Topic")
                
                # Initialize topic revealed state
                if 'topic_revealed' not in st.session_state:
                    st.session_state.topic_revealed = False
                if 'prep_timer_active' not in st.session_state:
                    st.session_state.prep_timer_active = False
                if 'prep_time_remaining' not in st.session_state:
                    st.session_state.prep_time_remaining = 30
                if 'prep_start_time' not in st.session_state:
                    st.session_state.prep_start_time = None
                
                # Check if this is impromptu mode
                is_impromptu = st.session_state.practice_mode == "impromptu"
                
                if is_impromptu:
                    # Two column layout for topic and timer/recorder
                    topic_col1, topic_col2 = st.columns([2, 1])
                    
                    with topic_col1:
                        if not st.session_state.topic_revealed:
                            # Covered topic with reveal button
                            st.markdown(f"""
                            <div style="background: linear-gradient(135deg, #fa709a 0%, #fee140 100%); padding: 20px; border-radius: 15px; margin: 10px 0; text-align: center;">
                                <p style="font-size: 24px; font-weight: bold; margin: 10px 0; color: #333;">🔒 Topic Hidden</p>
                                <p style="font-size: 16px; color: #666;">Click below to reveal your topic</p>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            if st.button("👁️ Click to View Prompt", use_container_width=True, type="primary"):
                                st.session_state.topic_revealed = True
                                st.session_state.prep_timer_active = True
                                st.session_state.prep_start_time = time.time()
                                st.rerun()
                        else:
                            # Show revealed topic
                            st.markdown(f"""
                            <div style="background: linear-gradient(135deg, #fa709a 0%, #fee140 100%); padding: 20px; border-radius: 15px; margin: 10px 0;">
                                <p style="font-size: 24px; font-weight: bold; margin: 10px 0; color: #333;">"{st.session_state.practice_topic}"</p>
                            </div>
                            """, unsafe_allow_html=True)
                            # New topic button below
                            if st.button("🎲 Roll New Topic", use_container_width=True):
                                st.session_state.practice_topic = get_random_topic(st.session_state.practice_mode)
                                st.rerun()
                    
                    with topic_col2:
                        if st.session_state.topic_revealed:
                            # Prep timer
                            if st.session_state.prep_timer_active and st.session_state.prep_start_time:
                                elapsed = time.time() - st.session_state.prep_start_time
                                remaining = max(30 - elapsed, 0)
                                st.session_state.prep_time_remaining = remaining
                                if remaining > 0:
                                    # Display timer
                                    timer_color = "#0a9396" if remaining > 10 else "#9b2226"
                                    st.markdown(f"""
                                    <div style="background: {timer_color}; padding: 10px; border-radius: 15px; text-align: center; color: white; margin-bottom: 10px;">
                                        <h3>⏱️ Prep Time</h3>
                                        <h2>{remaining:.0f}s</h2>
                                    </div>
                                    """, unsafe_allow_html=True)
                                    time.sleep(0.1)
                                    st.rerun()
                                else:
                                    st.session_state.prep_timer_active = False
                            
                            # Record button below timer
                            if AUDIO_AVAILABLE:
                                audio_bytes = audio_recorder(
                                text="🔴 Record",
                                recording_color="#9b2226",
                                neutral_color="#0a9396",
                                icon_name="microphone",
                                icon_size="2x",
                                key="impromptu_recorder"
                            )
                            else:
                                st.warning("Install audio_recorder_streamlit to enable audio recording.")
                                audio_bytes = None
                            
                            
                            st.write("— or —")

                            uploaded_file = st.file_uploader(
                                "Upload a WAV file",
                                type=["wav"])
                            
                            # Handle recording for impromptu
                            if audio_bytes:
                                st.session_state.audio_bytes = audio_bytes
                    
                
                else:
                    # Non-impromptu modes - show topic normally
                    st.markdown(f"""
                    <div style="background: linear-gradient(135deg, #fa709a 0%, #fee140 100%); padding: 20px; border-radius: 15px; margin: 10px 0;">
                        <p style="font-size: 24px; font-weight: bold; margin: 10px 0; color: #333;">"{st.session_state.practice_topic}"</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    if st.button("🎲 Roll New Topic", use_container_width=True):
                        st.session_state.practice_topic = get_random_topic(st.session_state.practice_mode)
                        st.rerun()
            
        
        with col2:
            # Pro tips
            st.markdown("### 💡 PRO TIPS")
            for i, tip in enumerate(mode_config["tips"][:4], 1):
                st.markdown(f"""
                <div style="background: rgba(255,255,255,0.1); border-left: 4px solid #ffd700; padding: 10px; margin: 5px 0; border-radius: 5px;">
                    <strong>{i}.</strong> {tip}
                </div>
                """, unsafe_allow_html=True)
        
        # Recording Section (only show for non-impromptu or if impromptu and topic revealed)
        is_impromptu = st.session_state.practice_mode == "impromptu"
        show_recorder = not is_impromptu or (is_impromptu and st.session_state.get('topic_revealed', False))
        
        if not st.session_state.show_analysis and not is_impromptu:
            
            st.markdown("### Start Your Mission")
            if AUDIO_AVAILABLE:
                audio_bytes = audio_recorder(
                text="🔴 Record",
                recording_color="#9b2226",
                neutral_color="#0a9396",
                icon_name="microphone",
                icon_size="2x",
                key="impromptu_recorder"
            )
            else:
                st.warning("Install audio_recorder_streamlit to enable audio recording.")
                audio_bytes = None
            st.write("— or —")

            uploaded_file = st.file_uploader(
                "Upload a WAV file",
                type=["wav"])
            
            if audio_bytes:
                st.session_state.audio_bytes = audio_bytes
        
        # Handle recording completion
        if st.session_state.audio_bytes and not st.session_state.show_analysis:
            try:
                audio_buffer = BytesIO(st.session_state.audio_bytes)
                sample_rate, audio_data = wavfile.read(audio_buffer)
                duration = len(audio_data) / sample_rate
                
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%); padding: 10px; border-radius: 15px; text-align: center; color: white; margin: 10px 0;">
                    <h3>✅ RECORDING COMPLETE!</h3>
                </div>
                """, unsafe_allow_html=True)
                
                # Big analyze button
                if st.button("🚀 ANALYZE", use_container_width=True, type="primary"):
                    with st.spinner("🔮 AI is analyzing your performance..."):
                        try:
                            result = analyze_audio(st.session_state.audio_bytes)
                            
                            if result.get("success"):
                                st.session_state.analysis_result = result
                                
                                # Add session_id to result before saving
                                result["session_id"] = st.session_state.session_id
                                result["practice_mode"] = st.session_state.practice_mode
                                result["practice_topic"] = st.session_state.practice_topic
                                
                                # Save recording
                                recording_id = save_recording(result, st.session_state.audio_bytes, duration)
                                
                                # Evaluate performance
                                words = result["data"].get("words", [])
                                filler_count = sum(1 for w in words if w.get("filler", False))
                                filler_pct = (filler_count / len(words) * 100) if len(words) > 0 else 0
                                
                                actual_metrics = {
                                    "duration": duration,
                                    "filler_pct": filler_pct,
                                    "wpm": result["data"].get("summary", {}).get("average_speaking_rate", 120),
                                    "clarity_score": result["data"].get("summary", {}).get("clarity", 0)
                                }
                                
                                evaluation = evaluate_performance(mode_config, actual_metrics)
                                st.session_state.evaluation = evaluation
                                
                                # Calculate XP earned
                                goals_met = evaluation["overall"]["goals_met"]
                                xp_earned = goals_met * 25
                                st.session_state.xp_earned = xp_earned
                                st.session_state.total_xp += xp_earned
                                
                                st.session_state.show_analysis = True
                                st.rerun()
                            else:
                                st.error(f"❌ Analysis failed: {result.get('error')}")
                        except Exception as e:
                            st.error(f"❌ Error: {e}")
            except Exception as e:
                st.error(f"Error: {e}")
        
        # Show Analysis Results
        elif st.session_state.show_analysis:
            if 'evaluation' in st.session_state and st.session_state.evaluation:
                eval_results = st.session_state.evaluation
                overall = eval_results["overall"]
                success_rate = overall["success_rate"]
                
                # Objective breakdown
                st.markdown("### Target Breakdown")
                
                cols = st.columns(4)
                col_idx = 0
                
                for key, result in eval_results.items():
                    if key == "overall":
                        continue
                    
                    met = result["met"]
                    icon = "✅" if met else "❌"
                    bg_color = "#0a9396" if met else "#9b2226"
                    
                    with cols[col_idx % 4]:
                        if key == "duration":
                            st.markdown(f"""
                            <div style="background: {bg_color}; padding: 15px; border-radius: 10px; margin: 10px 0; color: white;">
                                <h3>{icon} Duration </h3>
                                <h2>{result['actual']:.0f}s</h2>
                                <p>Target: {result['target']}s</p>
                            </div>
                            """, unsafe_allow_html=True)
                        elif key == "filler_pct":
                            st.markdown(f"""
                            <div style="background: {bg_color}; padding: 15px; border-radius: 10px; margin: 10px 0; color: white;">
                                <h3>{icon} Filler Words</h3>
                                <h2>{result['actual']:.1f}%</h2>
                                <p>Target: ≤{result['target']}%</p>
                            </div>
                            """, unsafe_allow_html=True)
                        elif key == "wpm":
                            st.markdown(f"""
                            <div style="background: {bg_color}; padding: 15px; border-radius: 10px; margin: 10px 0; color: white;">
                                <h3>{icon} Pace </h3>
                                <h2>{result['actual']:.0f} WPM</h2>
                                <p>Target: {result['target_min']}-{result['target_max']}</p>
                            </div>
                            """, unsafe_allow_html=True)
                        elif key == "clarity":
                            st.markdown(f"""
                            <div style="background: {bg_color}; padding: 15px; border-radius: 10px; margin: 10px 0; color: white;">
                                <h3>{icon} Clarity </h3>
                                <h2>{result['actual']:.0f}/100</h2>
                                <p>Target: ≥{result['target']}</p>
                            </div>
                            """, unsafe_allow_html=True)
                    
                    col_idx += 1
                
                st.divider()
                
                # Detailed Analysis
                if 'analysis_result' in st.session_state:
                    result = st.session_state.analysis_result
                    
                    if result.get("data") and result["data"].get("sentences"):
                        st.markdown("### Transcript and Analysis")
                        sentences = result["data"].get("sentences", [])
                        words = result["data"].get("words", [])
                        
                        # Interactive transcript
                        html_content = '<div style="font-size: 18px; line-height: 2.5; word-wrap: break-word; padding: 10px;">'
                        
                        word_index = 0
                        for sentence_data in sentences:
                            sentence_text = sentence_data.get("text", "")
                            grammar_errors = sentence_data.get("grammar_errors", [])
                            has_errors = len(grammar_errors) > 0
                            
                            if has_errors:
                                error_tooltip = "Grammar: " + ", ".join(grammar_errors)
                                html_content += f'<div style="border-bottom: 2px dashed #ff6b6b; cursor: help; margin-bottom: 10px; padding-bottom: 5px;" title="{error_tooltip}">'
                            else:
                                html_content += '<div style="margin-bottom: 10px;">'
                            
                            sentence_words = sentence_text.split()
                            
                            for word in sentence_words:
                                clean_word = word.strip('.,!?;:\'"').lower()
                                
                                if word_index < len(words):
                                    word_prop = words[word_index]
                                    is_mispronounced = len(word_prop.get("mispronounced", [])) > 0
                                    is_filler = word_prop.get("filler", False)
                                    is_mumbled = word_prop.get("mumbled", False)
                                    
                                    if clean_word == word_prop.get("word", "").lower().strip('.,!?;:\'"'):
                                        word_index += 1
                                        
                                        if is_mumbled:
                                            html_content += f'<span style="background-color: #9b59b6; color: white; padding: 2px 6px; border-radius: 3px; margin: 0 2px;">{word}</span> '
                                        elif is_mispronounced:
                                            html_content += f'<span style="background-color: #ff4444; color: white; padding: 2px 6px; border-radius: 3px; margin: 0 2px;">{word}</span> '
                                        elif is_filler:
                                            html_content += f'<span style="background-color: #ffdd00; color: black; padding: 2px 6px; border-radius: 3px; margin: 0 2px;">{word}</span> '
                                        else:
                                            html_content += f'<span>{word}</span> '
                                    else:
                                        html_content += f'<span>{word}</span> '
                                else:
                                    html_content += f'<span>{word}</span> '
                            
                            html_content += '</div>'
                        
                        html_content += '</div>'
                        
                        # Legend
                        html_content += '''
                        <div style="margin-top: 20px; padding: 15px; background-color: #f8f9fa; border-radius: 8px;">
                            <span style="background-color: #9b59b6; color: white; padding: 4px 8px; border-radius: 4px; margin: 5px; display: inline-block;">Mumbled</span>
                            <span style="background-color: #ff4444; color: white; padding: 4px 8px; border-radius: 4px; margin: 5px; display: inline-block;">Mispronounced</span>
                            <span style="background-color: #ffdd00; color: black; padding: 4px 8px; border-radius: 4px; margin: 5px; display: inline-block;">Filler</span>
                            <span style="border-bottom: 2px dashed #ff6b6b; padding: 4px 8px; margin: 5px; display: inline-block;">Grammar Error</span>
                        </div>
                        '''
                        
                        st.markdown(html_content, unsafe_allow_html=True)
                        
                        # Audio playback
                        st.audio(st.session_state.audio_bytes, format='audio/wav')
                
                st.markdown("### Top Recommendations")
                if st.session_state.analysis_result.get("data", {}).get("summary", {}).get("Recommendations"):
                    recommendations = st.session_state.analysis_result["data"]["summary"]["Recommendations"]
                    for rec in recommendations:
                        if " - " in rec:
                            word = rec.split(" - ")[0]
                            priority = rec.split(" - ")[1]
                            if priority == "1":
                                st.write(f"- {word} (High Priority)")
                            elif priority == "2":
                                st.write(f"- {word} (Medium Priority)")
                            else:
                                st.write(f"- {word} (Lower Priority)")
                        else:
                            st.write(f"- {rec}")
                
        # Action buttons
        st.divider()
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🔄 RETRY MISSION", use_container_width=True, type="primary"):
                st.session_state.audio_bytes = None
                st.session_state.show_analysis = False
                st.session_state.evaluation = None
                st.session_state.topic_revealed = False
                st.session_state.prep_timer_active = False
                st.session_state.prep_start_time = None
                st.rerun()
        
        with col2:
            if st.button("🎯 NEW MISSION", use_container_width=True):
                st.session_state.practice_mode = None
                st.session_state.practice_topic = None
                st.session_state.audio_bytes = None
                st.session_state.show_analysis = False
                st.session_state.evaluation = None
                st.session_state.topic_revealed = False
                st.session_state.prep_timer_active = False
                st.session_state.prep_start_time = None
                st.rerun()

# ==================== HISTORY TAB ====================
with history_tab:
    
    if not session_history:
        st.info("🎮 No missions in this session yet! Start your first challenge!")
    else:
        stats = get_statistics()
        
        # Stats display
        cols = st.columns(4)
        with cols[0]:
            st.markdown(f"""
            <div style="background: linear-gradient(50deg, #001219 100%); padding: 20px; border-radius: 15px; text-align: center; color: white;">
                <h3>MISSIONS</h3>
                <h1>{len(session_history)}</h1>
            </div>
            """, unsafe_allow_html=True)
        
        with cols[1]:
            # Calculate session averages
            session_wpm = np.mean([h['metrics']['wpm'] for h in session_history]) if session_history else 0
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, #005f73); padding: 20px; border-radius: 15px; text-align: center; color: white;">
                <h3>AVG PACE</h3>
                <h1>{session_wpm:.0f}</h1>
            </div>
            """, unsafe_allow_html=True)
        
        with cols[2]:
            session_clarity = np.mean([h.get('scores', {}).get('clarity_score', 0) for h in session_history if h.get('scores')]) if session_history else 0
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, #001219 100%); padding: 20px; border-radius: 15px; text-align: center; color: white;">
                <h3>AVG CLARITY</h3>
                <h1>{session_clarity:.0f}</h1>
            </div>
            """, unsafe_allow_html=True)
        
        with cols[3]:
            session_fluency = np.mean([h.get('scores', {}).get('fluency_score', 0) for h in session_history if h.get('scores')]) if session_history else 0
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, #005f73); padding: 20px; border-radius: 15px; text-align: center; color: white;">
                <h3>AVG Fluency</h3>
                <h1>{session_fluency:.0f}</h1>
            </div>
            """, unsafe_allow_html=True)
        
        st.divider()
        
        # Mission log
        for idx, entry in enumerate(reversed(session_history)):
            timestamp = datetime.fromisoformat(entry["timestamp"])
            practice_mode = entry.get("practice_mode")
            
            mode_name = "Quick Record"
            if practice_mode and practice_mode in PRACTICE_MODES:
                mode_name = PRACTICE_MODES[practice_mode]['name']
            
            with st.expander(f"🎯 Mission #{len(session_history)-idx}: {mode_name} - {timestamp.strftime('%m/%d %H:%M')}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write("**📊 Stats**")
                    st.write(f"Words: {entry['metrics']['total_words']}")
                    st.write(f"Duration: {entry['duration']:.0f}s")
                    st.write(f"WPM: {entry['metrics']['wpm']:.0f}")
                
                with col2:
                    st.write("**⚠️ Errors**")
                    st.write(f"Filler: {entry['metrics']['filler_pct']:.1f}%")
                    st.write(f"Mispronounced: {entry['metrics']['mispronounced_pct']:.1f}%")
                
                with col3:
                    st.write("**🏆 Score**")
                    if entry.get("scores"):
                        st.write(f"Clarity: {entry['scores'].get('clarity_score', 'N/A')}/100")
                        st.write(f"Fluency: {entry['scores'].get('fluency_score', 'N/A')}/100")
                
                if st.button("🗑️ Delete", key=f"del_{entry['id']}"):
                    delete_recording(entry['id'])
                    st.rerun()

# ==================== PROGRESS TAB ====================
with progress_tab:
    st.header("📈 SESSION STATS")
    
    if len(session_history) == 0:
        st.info("Complete missions to see your stats!")
    else:
        # Progress chart
        fig = create_progress_chart(session_history)
        if fig:
            st.plotly_chart(fig, use_container_width=True)
        
        # Improvement metrics
        if len(session_history) >= 2:
            st.divider()
            st.write("**IMPROVEMENT**")
            
            improvements = create_improvement_summary(session_history)
            
            cols = st.columns(3)
            
            with cols[0]:
                change = improvements["filler_pct"]["change"]
                color = "#0a9396" if change < 0 or improvements['filler_pct']['after'] == 0 else "#9b2226"
                st.markdown(f"""
                <div style="background: {color}; padding: 20px; border-radius: 15px; text-align: center; color: white;">
                    <h3>FILLER WORDS</h3>
                    <h1>{improvements['filler_pct']['after']:.1f}%</h1>
                    <h3>{change:+.1f}%</h3>
                </div>
                """, unsafe_allow_html=True)
            
            with cols[1]:
                change = improvements["mispronounced_pct"]["change"]
                color = "#0a9396" if change < 0 or improvements['mispronounced_pct']['after'] == 0 else "#9b2226"
                st.markdown(f"""
                <div style="background: {color}; padding: 20px; border-radius: 15px; text-align: center; color: white;">
                    <h3>MISPRONOUNCED</h3>
                    <h1>{improvements['mispronounced_pct']['after']:.1f}%</h1>
                    <h3>{change:+.1f}%</h3>
                </div>
                """, unsafe_allow_html=True)
            
            with cols[2]:
                change = improvements["wpm"]["change"]
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #0a9396 0%, #0a9396 100%); padding: 20px; border-radius: 15px; text-align: center; color: white;">
                    <h3>SPEAKING PACE</h3>
                    <h1>{improvements['wpm']['after']:.0f}</h1>
                    <h3>{change:+.0f} WPM</h3>
                </div>
                """, unsafe_allow_html=True)
        
        # Detailed charts
        if len(session_history) >= 2:
            st.divider()
            fig = create_error_distribution(session_history)
            if fig:
                st.plotly_chart(fig, use_container_width=True)

# Sidebar
with st.sidebar:
    st.markdown("### 🎮 SESSION INFO")
    st.write(f"**Session:** {st.session_state.session_id}")
    st.write(f"**Recordings:** {len(session_history)}")
    
    st.divider()
    st.markdown("### 🎮 ACHIEVEMENTS")
    
    # Calculate achievements
    if total_recordings >= 1:
        st.markdown("🏅 **First Steps** - Complete 1 mission")
    if total_recordings >= 5:
        st.markdown("⭐ **Getting Started** - Complete 5 missions")
    if total_recordings >= 10:
        st.markdown("🌟 **Dedicated** - Complete 10 missions")