"""
Module for creating visualizations and charts
"""
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import pandas as pd

def create_progress_chart(history):
    """
    Create a line chart showing progress over time
    
    Args:
        history: List of recording entries
    
    Returns:
        plotly figure
    """
    if not history:
        return None
    
    # Extract data - use trial numbers instead of dates
    trial_numbers = [f"Trial {i+1}" for i in range(len(history))]
    
    # Check if scores are available
    has_scores = any(e.get("scores") for e in history)
    
    if has_scores:
        clarity = [e.get("scores", {}).get("clarity", 0) for e in history]
        fluency = [e.get("scores", {}).get("fluency", 0) for e in history]
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=trial_numbers, 
            y=clarity, 
            name="Clarity Score",
            mode='lines+markers',
            line=dict(color='#3498db', width=3),
            marker=dict(size=10)
        ))
        
        fig.add_trace(go.Scatter(
            x=trial_numbers, 
            y=fluency, 
            name="Fluency Score",
            mode='lines+markers',
            line=dict(color='#2ecc71', width=3),
            marker=dict(size=10)
        ))
        fig.update_yaxes(range=[0, None])
        fig.update_layout(
            title="Speech Quality Progress Over Trials",
            xaxis_title="Trial",
            yaxis_title="Score (0-100)",
            hovermode='x unified',
            yaxis=dict(range=[0, 100]),
            height=400
        )
    else:
        # Fallback to basic metrics if no scores
        filler_pct = [e["metrics"]["filler_pct"] for e in history]
        mispronounced_pct = [e["metrics"]["mispronounced_pct"] for e in history]
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=trial_numbers, 
            y=filler_pct, 
            name="Filler Words %",
            mode='lines+markers',
            line=dict(color='#e74c3c', width=3),
            marker=dict(size=10)
        ))
        
        fig.add_trace(go.Scatter(
            x=trial_numbers, 
            y=mispronounced_pct, 
            name="Mispronounced %",
            mode='lines+markers',
            line=dict(color='#f39c12', width=3),
            marker=dict(size=10)
        ))
        fig.update_yaxes(range=[0, None])
        fig.update_layout(
            title="Error Rates Over Trials",
            xaxis_title="Trial",
            yaxis_title="Percentage (%)",
            hovermode='x unified',
            height=400
        )
    
    return fig

def create_metrics_comparison(history, metric_name):
    """
    Create a bar chart comparing a specific metric across recordings
    
    Args:
        history: List of recording entries
        metric_name: Name of metric to compare
    
    Returns:
        plotly figure
    """
    if not history:
        return None
    
    # Use trial numbers instead of dates
    trial_numbers = [f"Trial {i+1}" for i in range(len(history))]
    values = [e["metrics"].get(metric_name, 0) for e in history]
    
    # Color based on improvement
    colors = []
    for i in range(len(values)):
        if i == 0:
            colors.append('#95a5a6')  # Gray for first
        elif values[i] < values[i-1]:
            colors.append('#2ecc71')  # Green for improvement (lower is better for errors)
        elif values[i] > values[i-1]:
            colors.append('#e74c3c')  # Red for decline
        else:
            colors.append('#95a5a6')  # Gray for no change
    
    fig = go.Figure(data=[
        go.Bar(
            x=trial_numbers,
            y=values,
            marker_color=colors,
            text=[f"{v:.1f}%" if 'pct' in metric_name else f"{v:.0f}" for v in values],
            textposition='outside'
        )
    ])
    
    fig.update_layout(
        title=f"{metric_name.replace('_', ' ').title()} Over Trials",
        xaxis_title="Trial",
        yaxis_title="Value",
        showlegend=False,
        height=350
    )
    
    return fig

def create_wpm_gauge(wpm):
    """
    Create a gauge chart for WPM
    
    Args:
        wpm: Words per minute
    
    Returns:
        plotly figure
    """
    # Determine color based on WPM range
    if 100 <= wpm <= 150:
        color = "#2ecc71"  # Green
        rating = "Good"
    elif 80 <= wpm < 100 or 150 < wpm <= 160:
        color = "#f39c12"  # Yellow
        rating = "Acceptable"
    else:
        color = "#e74c3c"  # Red
        rating = "Needs Work"
    
    fig = go.Figure(go.Indicator(
        mode = "gauge+number+delta",
        value = wpm,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': f"Speaking Pace - {rating}"},
        delta = {'reference': 125, 'increasing': {'color': "#f39c12"}, 'decreasing': {'color': "#f39c12"}},
        gauge = {
            'axis': {'range': [None, 200], 'tickwidth': 1},
            'bar': {'color': color},
            'bgcolor': "white",
            'borderwidth': 2,
            'bordercolor': "gray",
            'steps': [
                {'range': [0, 80], 'color': '#ffebee'},
                {'range': [80, 100], 'color': '#fff9e6'},
                {'range': [100, 150], 'color': '#e8f5e9'},
                {'range': [150, 160], 'color': '#fff9e6'},
                {'range': [160, 200], 'color': '#ffebee'}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': 150
            }
        }
    ))
    
    fig.update_layout(height=300)
    
    return fig

def create_error_distribution(history):
    """
    Create a stacked bar chart showing error distribution
    
    Args:
        history: List of recording entries
    
    Returns:
        plotly figure
    """
    if not history:
        return None
    
    # Use trial numbers instead of dates
    trial_numbers = [f"Trial {i+1}" for i in range(len(history))]
    filler = [e["metrics"]["filler_count"] for e in history]
    mispronounced = [e["metrics"]["mispronounced_count"] for e in history]
    mumbled = [e["metrics"]["mumbled_count"] for e in history]
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Filler Words',
        x=trial_numbers,
        y=filler,
        marker_color='#f39c12'
    ))
    
    fig.add_trace(go.Bar(
        name='Mispronounced',
        x=trial_numbers,
        y=mispronounced,
        marker_color='#e74c3c'
    ))
    
    fig.add_trace(go.Bar(
        name='Mumbled',
        x=trial_numbers,
        y=mumbled,
        marker_color='#9b59b6'
    ))
    fig.update_yaxes(range=[0, None])

    fig.update_layout(
        title='Error Distribution Across Trials',
        xaxis_title='Trial',
        yaxis_title='Count',
        barmode='stack',
        height=350
    )
    
    return fig

def create_improvement_summary(history):
    """
    Create a summary visualization showing improvement
    
    Args:
        history: List of recording entries
    
    Returns:
        dict with improvement metrics
    """
    if len(history) < 2:
        return None
    
    first = history[0]
    latest = history[-1]
    
    improvements = {
        "filler_pct": {
            "before": first["metrics"]["filler_pct"],
            "after": latest["metrics"]["filler_pct"],
            "change": first["metrics"]["filler_pct"] - latest["metrics"]["filler_pct"]
        },
        "mispronounced_pct": {
            "before": first["metrics"]["mispronounced_pct"],
            "after": latest["metrics"]["mispronounced_pct"],
            "change": first["metrics"]["mispronounced_pct"] - latest["metrics"]["mispronounced_pct"]
        },
        "mumbled_pct": {
            "before": first["metrics"]["mumbled_pct"],
            "after": latest["metrics"]["mumbled_pct"],
            "change": first["metrics"]["mumbled_pct"] - latest["metrics"]["mumbled_pct"]
        },
        "wpm": {
            "before": first["metrics"]["wpm"],
            "after": latest["metrics"]["wpm"],
            "change": latest["metrics"]["wpm"] - first["metrics"]["wpm"]
        }
    }
    
    # Add scores if available
    if first.get("scores") and latest.get("scores"):
        improvements["clarity"] = {
            "before": first["scores"].get("clarity", 0),
            "after": latest["scores"].get("clarity", 0),
            "change": latest["scores"].get("clarity", 0) - first["scores"].get("clarity", 0)
        }
        improvements["fluency"] = {
            "before": first["scores"].get("fluency", 0),
            "after": latest["scores"].get("fluency", 0),
            "change": latest["scores"].get("fluency", 0) - first["scores"].get("fluency", 0)
        }
    
    return improvements

def create_heatmap_calendar(history):
    """
    Create a calendar heatmap showing practice frequency
    
    Args:
        history: List of recording entries
    
    Returns:
        plotly figure
    """
    if not history:
        return None
    
    dates = [datetime.fromisoformat(e["timestamp"]).date() for e in history]
    date_counts = {}
    
    for date in dates:
        date_str = date.strftime("%Y-%m-%d")
        date_counts[date_str] = date_counts.get(date_str, 0) + 1
    
    df = pd.DataFrame(list(date_counts.items()), columns=['Date', 'Recordings'])
    df['Date'] = pd.to_datetime(df['Date'])
    
    fig = px.density_heatmap(
        df,
        x=df['Date'].dt.day_name(),
        y=df['Date'].dt.isocalendar().week,
        z='Recordings',
        color_continuous_scale='Greens',
        title='Practice Frequency Heatmap'
    )
    
    fig.update_layout(height=300)
    
    return fig