# 🎮 VCT Player Performance Dashboard

A professional analytics dashboard for VALORANT Champions Tour (VCT) esports data. This tool scrapes granular match and player statistics from [VLR.gg](https://vlr.gg) to provide deep insights into player performance across tournaments and different time horizons.

![Dashboard Preview](assets/dashboard_preview.png)

## 🚀 Features

- **Tier 1 Focus**: Tracks the official VCT circuit (Kickoffs, Stage Leagues, Masters, Champions, LOCK//IN) from 2023 onwards.
- **Historical Masters/Champions**: Includes additional specialized coverage for all **Masters and Champions events back to 2021**.
- **Sequential Filtering**: Effortlessly drill down from VCT Leagues (Americas, EMEA, Pacific, CN, International) to specific teams.
- **Advanced Visualization**: Interactive Plotly scatter plots comparing **Average Combat Score (ACS)** vs **K/D Ratio**, with marker size representing **Average Damage per Round (ADR)**.
- **Time Horizon Analysis**: Track "current form" using rolling 30, 60, and 90-day aggregate stats, in addition to all-time performance.
- **Incremental Data Engine**: 
    - **Fast Sync**: Optimized for 5.0 requests per second (RPS) for rapid historical data retrieval.
    - **Smart Caching**: Match-level tracking ensures data is only fetched once.
    - **Deep Scout**: Iterates through 10 pages of VLR.gg event history to ensure full historical coverage.

## 🛠️ Tech Stack

- **UI/Frontend**: [Streamlit](https://streamlit.io/)
- **Visualizations**: [Plotly Express](https://plotly.com/python/plotly-express/)
- **Data Source**: [vlrdevapi](https://github.com/Vanshbordia/vlrdevapi) (fetching data from VLR.gg)
- **Data Processing**: [Pandas](https://pandas.pydata.org/)
- **Package Management**: [uv](https://github.com/astral-sh/uv)

## 📦 Setup & Installation

Ensure you have [uv](https://github.com/astral-sh/uv) installed.

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-username/vct-analytics.git
   cd vct-analytics
   ```

2. **Install dependencies**:
   ```bash
   uv sync
   ```

3. **Populate the data** (Optional):
   The repository includes a pre-populated `vct_data.json` with historical data up to **March 15, 2026**. To update with the latest matches, run the data manager:
   ```bash
   uv run data_manager.py
   ```

4. **Launch the Dashboard**:
   ```bash
   uv run streamlit run app.py
   ```

## 📊 Data Mapping logic

The dashboard automatically categorizes events into VCT Leagues using a strict Tier 1 keyword-mapping engine:
- **Americas**: VCT Americas Stage/Kickoff/League.
- **EMEA**: VCT EMEA Stage/Kickoff/League.
- **Pacific**: VCT Pacific Stage/Kickoff/League.
- **CN**: VCT China Stage/Kickoff/League.
- **International**: Masters, Champions, and LOCK//IN events (2021-2026).

## 📝 License

Local use only. Data belongs to VLR.gg and its respective owners.

## 🤝 Credits & API

This project is built using the following community resources:

- **Data Source**: [VLR.gg](https://vlr.gg) - The primary source for all Valorant competitive data.
- **API Client**: [vlrdevapi](https://github.com/Vanshbordia/vlrdevapi) - A type-safe Python client used for scraping and modeling VLR.gg data.

### Disclaimer
This project is an independent community tool and is **not affiliated** with VLR.gg or Riot Games. It should be used responsibly and in accordance with community guidelines.
