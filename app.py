import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os
from datetime import datetime

# Page config
st.set_page_config(page_title="VCT Analytics Dashboard", layout="wide")

# Custom CSS for premium developer aesthetic
st.html("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<style>
/* Main Background & Grid */
.stApp {
    background-color: #121212;
    background-image: 
        linear-gradient(90deg, rgba(128, 128, 128, 0.05) 1px, transparent 0px), 
        linear-gradient(rgba(128, 128, 128, 0.05) 1px, transparent 0px);
    background-size: 30px 30px;
}

/* Typography */
html, body, .stMarkdown {
    font-family: 'Inter', sans-serif !important;
}

h1, h2, h3 {
    font-weight: 700 !important;
    letter-spacing: -0.02em !important;
    color: #fafafa !important;
}

/* Sidebar Styling */
section[data-testid="stSidebar"] {
    background-color: #191919 !important;
    border-right: 1px solid rgba(102, 102, 102, 0.1);
}

section[data-testid="stSidebar"] .stMarkdown p {
    color: rgba(179, 179, 179, 0.8) !important;
}

/* Card & Container Polish */
div[data-testid="stExpander"] {
    background-color: rgba(25, 25, 25, 0.8) !important;
    border: 1px solid rgba(102, 102, 102, 0.2) !important;
    border-radius: 8px !important;
    backdrop-filter: blur(8px);
}

/* Interactive Elements */
.stButton button {
    background-color: #212121 !important;
    color: #fafafa !important;
    border: 1px solid rgba(102, 102, 102, 0.3) !important;
    border-radius: 6px !important;
    transition: all 0.2s ease;
}

.stButton button:hover {
    border-color: #fafafa !important;
    transform: translateY(-1px);
}

/* Fix for unreadable Selectboxes and Tags (White on White) */
div[data-baseweb="select"] > div {
    background-color: #212121 !important;
    color: #fafafa !important;
    border: 1px solid rgba(102, 102, 102, 0.3) !important;
}

[data-baseweb="tag"] {
    background-color: #333333 !important;
    color: #fafafa !important;
    border-radius: 4px !important;
}

div[role="listbox"] {
    background-color: #191919 !important;
    color: #fafafa !important;
    border: 1px solid rgba(102, 102, 102, 0.3) !important;
}

div[role="option"] {
    background-color: #191919 !important;
    color: #fafafa !important;
}

div[role="option"]:hover {
    background-color: #333333 !important;
}

/* Hide redundant Streamlit UI */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
</style>
""")

# Title and Description
st.title("🎮 VCT Player Performance Analytics")
st.markdown("""
<div style="color: rgba(179, 179, 179, 0.9); font-size: 1.1rem; margin-bottom: 2rem;">
    View player performance across VCT tournaments and time horizons. 
    Data is sourced from <a href="https://vlr.gg" style="color: #fafafa; text-decoration: none; border-bottom: 1px solid rgba(250, 250, 250, 0.3);">VLR.gg</a> via <code>vlrdevapi</code>.
</div>
""", unsafe_allow_html=True)

# Helper: Map event to VCT League
def map_to_vct_league(name, region):
    name_lower = name.lower()
    
    # EXCLUDE non-Tier 1
    if any(x in name_lower for x in ["vcl", "challengers", "game changers", "qualifier", "open", "trial", "ascension"]):
        return None
        
    # Year filter
    is_legacy_year = any(x in name_lower for x in ["2021", "2022"])
    is_international = any(x in name_lower for x in ["masters", "champions"])
    
    if is_legacy_year and not is_international:
        return None

    # International events
    if is_international or any(x in name_lower for x in ["lock//in", "lock in"]): 
        return "International"
    
    # Tier 1 League keywords
    if any(x in name_lower for x in ["americas kickoff", "americas stage", "americas league"]): return "Americas"
    if any(x in name_lower for x in ["emea kickoff", "emea stage", "emea league"]): return "EMEA"
    if any(x in name_lower for x in ["china kickoff", "china stage", "china league", "vct cn"]): return "CN"
    if any(x in name_lower for x in ["pacific kickoff", "pacific stage", "pacific league"]): return "Pacific"
    
    # Fallback to region
    region_map = {
        "United States": "Americas", "Brazil": "Americas", "Chile": "Americas", "Canada": "Americas",
        "Europe": "EMEA", "Germany": "EMEA", "Turkey": "EMEA", "Spain": "EMEA", "France": "EMEA",
        "China": "CN",
        "South Korea": "Pacific", "Japan": "Pacific", "Thailand": "Pacific", "Indonesia": "Pacific", "Singapore": "Pacific", "Australia": "Pacific"
    }
    return region_map.get(region)

# Load data
@st.cache_data
def load_data():
    if not os.path.exists("vct_data.json"):
        return None
    with open("vct_data.json", "r") as f:
        return json.load(f)

def get_df_from_data(data, view_type="Tournament"):
    player_rows = []
    
    if view_type == "Tournament":
        for p_id, p_info in data["players"].items():
            for e_id, t_stats in p_info["tournaments"].items():
                event_info = data["events"].get(e_id, {})
                event_name = event_info.get("name", "Unknown Event")
                league = event_info.get("league", "Other")
                if league == "Other":
                    league = map_to_vct_league(event_name, event_info.get("region", "Unknown"))
                
                if league is None:
                    continue
                start_date = event_info.get("start_date", "1970-01-01")
                map_count = t_stats.get("map_count", 0)
                total_kills = t_stats.get("total_kills", 0)
                total_deaths = t_stats.get("total_deaths", 0)
                kd = round(total_kills / total_deaths, 2) if total_deaths > 0 else 0
                
                if map_count > 0:
                    player_rows.append({
                        "Player": p_info["name"],
                        "Team": p_info.get("team_tag", "N/A"),
                        "League": league,
                        "Event": event_name,
                        "Start Date": start_date,
                        "ACS": round(t_stats["total_acs"] / map_count, 1),
                        "ADR": round(t_stats["total_adr"] / map_count, 1),
                        "KD": kd,
                        "KD Diff": t_stats["total_kd_diff"],
                        "Maps": map_count,
                        "View": "Tournament"
                    })
    else: # Timespan View
        span_mapping = {"30d": "Last 30 Days", "60d": "Last 60 Days", "90d": "Last 90 Days", "all": "All Time"}
        for p_id, p_info in data["players"].items():
            for span, s_stats in p_info["timespans"].items():
                # For Time Horizon, we still want a League if possible (based on latest team)
                league = "Other"
                # Find an event for this player to guess their current league if not known
                # Actually, better to just map based on their current team_tag
                # Since we don't have a team->league map easily, we'll try to find any tournament they played
                if p_info["tournaments"]:
                    e_id_sample = list(p_info["tournaments"].keys())[0]
                    e_info_sample = data["events"].get(e_id_sample, {})
                    league = e_info_sample.get("league", "Other")
                
                player_rows.append({
                    "Player": p_info["name"],
                    "Team": p_info.get("team_tag", "N/A"),
                    "League": league,
                    "Time Horizon": span_mapping.get(span, span),
                    "ACS": s_stats["acs"],
                    "KD": s_stats["kd"],
                    "ADR": s_stats["adr"],
                    "Rounds": s_stats["rounds"],
                    "View": "Time Horizon"
                })
                
    return pd.DataFrame(player_rows)

data = load_data()

if data is None:
    st.warning("No data found. Please run the update script from the sidebar.")
    df = pd.DataFrame()
else:
    # Sidebar Filters
    st.sidebar.header("📊 Visualization Settings")
    view_mode = st.sidebar.radio("View Mode", ["Tournament", "Time Horizon"])
    
    if view_mode == "Time Horizon":
        st.sidebar.info("💡 **Time Horizon** shows aggregate stats over a rolling period (e.g., last 60 days) regardless of tournament, giving a better sense of current form.")

    df = get_df_from_data(data, view_mode)
    
    if not df.empty:
        # Sequential Filtering
        # 1. League
        leagues = sorted(df["League"].unique())
        selected_league = st.sidebar.selectbox("Filter by League", ["All Leagues"] + leagues)
        
        filtered_df = df.copy()
        if selected_league != "All Leagues":
            filtered_df = filtered_df[filtered_df["League"] == selected_league]
            
        # 2. Tournament (if in Tournament mode)
        if view_mode == "Tournament":
            tournaments = sorted(filtered_df["Event"].unique())
            selected_event = st.sidebar.selectbox("Select Tournament", ["Overall (All Tournaments)"] + tournaments)
            
            if selected_event != "Overall (All Tournaments)":
                filtered_df = filtered_df[filtered_df["Event"] == selected_event]
            else:
                # AGGREGATE by Player if "Overall" is selected
                agg_df = filtered_df.groupby(["Player", "Team", "League"]).agg({
                    "ACS": lambda x: round((x * filtered_df.loc[x.index, "Maps"]).sum() / filtered_df.loc[x.index, "Maps"].sum(), 1),
                    "ADR": lambda x: round((x * filtered_df.loc[x.index, "Maps"]).sum() / filtered_df.loc[x.index, "Maps"].sum(), 1),
                    "KD": lambda x: round((x * filtered_df.loc[x.index, "Maps"]).sum() / filtered_df.loc[x.index, "Maps"].sum(), 2),
                    "Maps": "sum",
                    "Start Date": "max"
                }).reset_index()
                filtered_df = agg_df
                filtered_df["Event"] = "Overall"
        
        # 3. Time Horizon (if in Time Horizon mode)
        else:
            timespans = sorted(filtered_df["Time Horizon"].unique())
            timespan_choice = st.sidebar.selectbox("Select Time Horizon", timespans, index=timespans.index("All Time") if "All Time" in timespans else 0)
            filtered_df = filtered_df[filtered_df["Time Horizon"] == timespan_choice]

        # 4. Teams (filtered by previous choices)
        team_options = sorted(filtered_df["Team"].unique())
        selected_teams = st.sidebar.multiselect("Filter by Teams", team_options, default=team_options)
        filtered_df = filtered_df[filtered_df["Team"].isin(selected_teams)]
        
        # 5. Thresholds
        if view_mode == "Tournament":
            min_maps = st.sidebar.slider("Min Maps Played", 1, int(filtered_df["Maps"].max()) if not filtered_df.empty else 10, 1)
            filtered_df = filtered_df[filtered_df["Maps"] >= min_maps]
        else:
            min_rounds = st.sidebar.slider("Min Rounds Played", 10, int(filtered_df["Rounds"].max()) if not filtered_df.empty else 100, 50)
            filtered_df = filtered_df[filtered_df["Rounds"] >= min_rounds]

        # Main Plot
        st.subheader(f"🚀 {view_mode} Performance Analysis")
        
        y_axis = "KD"
        
        if not filtered_df.empty:
            fig = px.scatter(
                filtered_df,
                x="ACS",
                y=y_axis,
                size="ADR",
                color="Team",
                hover_name="Player",
                hover_data=["Team", "ADR", "Maps" if view_mode == "Tournament" else "Rounds"],
                title=f"ACS vs {y_axis} (Size by ADR)",
                template="plotly_dark",
                height=650,
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            
            fig.update_layout(
                xaxis_title="Average Combat Score",
                yaxis_title="K/D Ratio",
                font=dict(family="Inter, sans-serif", size=14),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                margin=dict(l=20, r=20, t=60, b=20),
                xaxis=dict(gridcolor='rgba(128, 128, 128, 0.1)', zerolinecolor='rgba(128, 128, 128, 0.2)'),
                yaxis=dict(gridcolor='rgba(128, 128, 128, 0.1)', zerolinecolor='rgba(128, 128, 128, 0.2)')
            )
            
            st.plotly_chart(fig, width='stretch')
            
            # 4. Data Table Sorting
            with st.expander("📋 View Raw Data Table"):
                if view_mode == "Tournament":
                    sort_cols = ["Team", "Player"]
                    asc = [True, True]
                    if "Start Date" in filtered_df.columns:
                        sort_cols = ["Start Date"] + sort_cols
                        asc = [False] + asc
                    
                    display_table = filtered_df.sort_values(by=sort_cols, ascending=asc)
                else:
                    display_table = filtered_df.sort_values(by=["Team", "Player"])
                
                # Drop technical columns
                if "View" in display_table.columns:
                    display_table = display_table.drop(columns=["View"])
                
                # Reorder columns for better readability if Tournament View
                if view_mode == "Tournament" and "Start Date" in display_table.columns:
                    cols = ["Start Date", "Event", "League", "Team", "Player", "ACS", "KD", "ADR", "Maps"]
                    existing_cols = [c for c in cols if c in display_table.columns]
                    display_table = display_table[existing_cols]

                st.dataframe(display_table, width='stretch')

        else:
            st.info("No players found matching current filters.")

    else:
        st.info("No players found matching current filters.")

# Sidebar Admin
st.sidebar.markdown("---")
st.sidebar.header("⚙️ Data Management")
last_updated = data["last_updated"] if data and "last_updated" in data else "Never"
st.sidebar.write(f"Last updated: {last_updated}")

if st.sidebar.button("Update Data from VLR.gg"):
    with st.spinner("Fetching latest data... this may take a few minutes."):
        import subprocess
        result = subprocess.run(["uv", "run", "python", "data_manager.py"], capture_output=True, text=True)
        if result.returncode == 0:
            st.sidebar.success("Data updated successfully!")
            st.cache_data.clear()
            st.rerun()
        else:
            st.sidebar.error("Error updating data.")
            st.sidebar.code(result.stderr)
