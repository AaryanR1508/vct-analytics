import json
import os
import time
from datetime import datetime, timedelta
import vlrdevapi as vlr

# Configuration
DATA_FILE = "vct_data.json"
CACHE_EXPIRY_HOURS = 24  # How often to refresh time-based stats (30/60/90d)

class VCTDataManager:
    def __init__(self):
        self.data = self._load_data()
        # Ensure rate limiting is active to avoid IP bans
        vlr.configure_rate_limit(requests_per_second=5.0)

    def _load_data(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, 'r') as f:
                    data = json.load(f)
                
                # Migration: Ensure all events have a 'league' key
                if "events" in data:
                    for eid, info in data["events"].items():
                        if "league" not in info or info["league"] == "Other":
                            info["league"] = self._map_to_vct_league(info.get("name", ""), info.get("region", ""))
                            
                # Migration: Force re-process for tournaments missing KD stats (kills/deaths)
                if "players" in data and "events" in data:
                    events_missing_kd = set()
                    for p_id, p_info in data["players"].items():
                        for e_id, t_stats in p_info.get("tournaments", {}).items():
                            if "total_kills" not in t_stats:
                                events_missing_kd.add(e_id)
                    
                    for e_id in events_missing_kd:
                        if e_id in data["events"]:
                            data["events"][e_id]["processed"] = False
                            data["events"][e_id]["processed_matches"] = []
                return data
            except Exception as e:
                print(f"Error loading data: {e}")
        return {"players": {}, "events": {}, "last_updated": None}

    def save_data(self):
        self.data["last_updated"] = datetime.now().isoformat()
        with open(DATA_FILE, 'w') as f:
            json.dump(self.data, f, indent=4)

    def _map_to_vct_league(self, name, region):
        """Maps an event to its VCT League (Americas, EMEA, CN, Pacific)."""
        name_lower = name.lower()
        
        # EXCLUDE Tier 2/3 and non-VCT main circuit
        if any(x in name_lower for x in ["vcl", "challengers", "game changers", "qualifier", "open", "trial", "ascension"]):
            return None
            
        # Year filter (User only wants 2023 onwards, EXCEPT for Masters/Champions)
        is_legacy_year = any(x in name_lower for x in ["2021", "2022"])
        is_international = any(x in name_lower for x in ["masters", "champions"])
        
        if is_legacy_year and not is_international:
            return None
            
        # International events (Tier 1)
        if is_international or any(x in name_lower for x in ["lock//in", "lock in"]): 
            return "International"
            
        # High priority keywords for main VCT leagues (Tier 1)
        if any(x in name_lower for x in ["americas kickoff", "americas stage", "americas league"]): return "Americas"
        if any(x in name_lower for x in ["emea kickoff", "emea stage", "emea league"]): return "EMEA"
        if any(x in name_lower for x in ["china kickoff", "china stage", "china league", "vct cn"]): return "CN"
        if any(x in name_lower for x in ["pacific kickoff", "pacific stage", "pacific league"]): return "Pacific"
        
        # Fallback for generic VCT naming if region matches
        if "vct" in name_lower:
            region_map = {
                "United States": "Americas", "Brazil": "Americas", "Chile": "Americas", "Canada": "Americas",
                "Europe": "EMEA", "Germany": "EMEA", "Turkey": "EMEA", "Spain": "EMEA", "France": "EMEA",
                "China": "CN",
                "South Korea": "Pacific", "Japan": "Pacific", "Thailand": "Pacific", "Indonesia": "Pacific", "Singapore": "Pacific", "Australia": "Pacific"
            }
            return region_map.get(region)
            
        return None

    def fetch_vct_events(self):
        """Scans for all VCT Tier events across multiple pages and updates the event list."""
        print("Scouting VCT events...")
        try:
            all_vct_events = []
            for page in range(1, 11):
                events = vlr.events.list_events(tier="vct", page=page)
                if not events: break
                all_vct_events.extend(events)
            
            for event in all_vct_events:
                e_id = str(event.id)
                region = event.region if hasattr(event, 'region') else "Unknown"
                league = self._map_to_vct_league(event.name, region)
                if league is None:
                    continue
                
                if e_id not in self.data["events"]:
                    self.data["events"][e_id] = {
                        "name": event.name,
                        "start_date": event.start_date.isoformat() if hasattr(event, 'start_date') else None,
                        "status": event.status,
                        "region": region,
                        "league": league,
                        "processed": False,
                        "processed_matches": []
                    }
                else:
                    self.data["events"][e_id]["status"] = event.status
                    self.data["events"][e_id]["region"] = region
                    self.data["events"][e_id]["league"] = league
            self.save_data()
        except Exception as e:
            print(f"Error fetching VCT events: {e}")

    def _extract_match_id(self, match_url):
        """Extracts match ID from VLR.gg URL."""
        if not match_url: return None
        try:
            parts = match_url.split('/')
            return parts[3] if len(parts) > 3 else None
        except Exception:
            return None

    def process_event_matches(self, event_id):
        """For a specific event, get all matches and their player stats."""
        e_id = str(event_id)
        event_info = self.data["events"].get(e_id)
        if not event_info:
            return
            
        print(f"Processing Event: {event_info['name']} (Status: {event_info['status']})")
        
        try:
            matches = vlr.events.matches(event_id)
            if not matches:
                print(f"  No matches found for event {event_id}")
                return

            processed_matches = event_info.get("processed_matches", [])
            new_matches_found = False

            for match in matches:
                m_id = self._extract_match_id(match.url)
                if not m_id or m_id in processed_matches:
                    continue
                
                print(f"  Fetching stats for new match {m_id}...")
                new_matches_found = True
                try:
                    series_matches = vlr.series.matches(m_id)
                    if not series_matches:
                        continue

                    for map_data in series_matches:
                        if not hasattr(map_data, 'players'):
                            continue
                            
                        for stat in map_data.players:
                            p_id = str(stat.player_id)
                            
                            if p_id not in self.data["players"]:
                                self.data["players"][p_id] = {
                                    "name": stat.name,
                                    "team_tag": stat.team_short,
                                    "timespans": {},
                                    "tournaments": {},
                                    "last_profile_sync": None
                                }
                            
                            if e_id not in self.data["players"][p_id]["tournaments"]:
                                self.data["players"][p_id]["tournaments"][e_id] = {
                                    "total_acs": 0,
                                    "total_kd_diff": 0,
                                    "total_adr": 0.0,
                                    "total_kills": 0,
                                    "total_deaths": 0,
                                    "map_count": 0
                                }
                            
                            tourney_entry = self.data["players"][p_id]["tournaments"][e_id]
                            # Ensure new keys exist for migrated data
                            for key in ["total_kills", "total_deaths"]:
                                if key not in tourney_entry:
                                    tourney_entry[key] = 0
                            tourney_entry["total_acs"] += stat.acs or 0
                            tourney_entry["total_adr"] += stat.adr or 0
                            tourney_entry["total_kd_diff"] += (stat.k - stat.d) if (stat.k is not None and stat.d is not None) else 0
                            tourney_entry["total_kills"] += stat.k if stat.k is not None else 0
                            tourney_entry["total_deaths"] += stat.d if stat.d is not None else 0
                            tourney_entry["map_count"] += 1
                    
                    processed_matches.append(m_id)
                            
                except Exception as e:
                    print(f"    Error processing match {m_id}: {e}")
                    continue

            self.data["events"][e_id]["processed_matches"] = processed_matches
            
            # Mark as fully processed ONLY if the event is completed
            if event_info["status"] == "completed":
                self.data["events"][e_id]["processed"] = True
                print(f"  Event {e_id} marked as fully processed.")

            if new_matches_found:
                self.save_data()
        except Exception as e:
            print(f"Error processing event {event_id}: {e}")

    def sync_player_timespans(self, player_id):
        """Fetches the 30d, 60d, 90d, and All-Time stats for a player."""
        p_id = str(player_id)
        player = self.data["players"][p_id]
        
        last_sync = player.get("last_profile_sync")
        if last_sync:
            try:
                last_sync_dt = datetime.fromisoformat(last_sync)
                if datetime.now() - last_sync_dt < timedelta(hours=CACHE_EXPIRY_HOURS):
                    return 
            except Exception:
                pass

        print(f"Syncing timespan stats for {player['name']} ({p_id})...")
        
        intervals = ["30d", "60d", "90d", "all"]
        for span in intervals:
            try:
                stats = vlr.players.agent_stats(player_id, timespan=span)
                if stats:
                    total_rounds = sum(s.rounds_played for s in stats if s.rounds_played)
                    if total_rounds > 0:
                        player["timespans"][span] = {
                            "acs": round(sum(s.acs * s.rounds_played for s in stats if s.acs and s.rounds_played) / total_rounds, 2),
                            "kd": round(sum(s.kd * s.rounds_played for s in stats if s.kd and s.rounds_played) / total_rounds, 2),
                            "adr": round(sum(s.adr * s.rounds_played for s in stats if s.adr and s.rounds_played) / total_rounds, 2),
                            "rounds": total_rounds
                        }
            except Exception as e:
                print(f"  Error fetching {span} stats for {p_id}: {e}")

        player["last_profile_sync"] = datetime.now().isoformat()
        self.save_data()

    def prune_data(self):
        """Elite pruning to enforce strict Tier 1 professional focus."""
        print("Pruning data to enforce ELITE Tier 1 focus...")
        initial_events = len(self.data["events"])
        initial_players = len(self.data["players"])

        # 1. Identify and remove non-Tier 1 events
        valid_events = {}
        for eid, info in self.data["events"].items():
            league = self._map_to_vct_league(info.get("name", ""), info.get("region", ""))
            if league:
                info["league"] = league
                valid_events[eid] = info
        
        self.data["events"] = valid_events

        # 2. Prune players using Elite Thresholds
        valid_players = {}
        now = datetime.now()
        eighteen_months_ago = now - timedelta(days=18*30)

        for pid, pinfo in self.data["players"].items():
            # Filter tournament history to only valid events
            pinfo["tournaments"] = {eid: stats for eid, stats in pinfo.get("tournaments", {}).items() if eid in valid_events}
            
            if not pinfo["tournaments"]:
                continue

            # ELITE THRESHOLDS:
            # A. Regional Requirement: Must have played in a major region (excludes one-off international filler teams)
            regions_played = {valid_events[eid]["league"] for eid in pinfo["tournaments"]}
            has_regional = any(r in ["Americas", "EMEA", "Pacific", "CN"] for r in regions_played)
            
            # B. Map Count: Min 5 Tier 1 maps (filters emergency subs/coaches)
            total_maps = sum(t["map_count"] for t in pinfo["tournaments"].values())
            
            # C. Recency: Active in last 18 months
            latest_date_str = max(valid_events[eid]["start_date"] for eid in pinfo["tournaments"] if valid_events[eid]["start_date"])
            latest_date = datetime.fromisoformat(latest_date_str) if latest_date_str else datetime(1970, 1, 1)
            is_recent = latest_date > eighteen_months_ago

            if has_regional and total_maps >= 5 and is_recent:
                valid_players[pid] = pinfo
        
        self.data["players"] = valid_players
        
        print(f"  Events: {initial_events} -> {len(self.data['events'])}")
        print(f"  Players: {initial_players} -> {len(self.data['players'])}")
        self.save_data()



    def update_all_vct(self, limit_events=None):
        """Main execution loop for full data population."""
        self.fetch_vct_events()
        self.prune_data()
        
        # Process any event that isn't marked as fully processed
        unprocessed = [eid for eid, info in self.data["events"].items() if not info.get("processed", False)]
        print(f"Found {len(unprocessed)} Tier 1 events to check/process.")
        
        for eid in unprocessed:
            self.process_event_matches(eid)
            
        # Only sync timespans for players who are still in our pruned dataset
        player_ids = list(self.data["players"].keys())
        print(f"Syncing Tier 1 stats for {len(player_ids)} active professionals...")
        for p_id in player_ids:
            self.sync_player_timespans(p_id)

if __name__ == "__main__":
    manager = VCTDataManager()
    manager.update_all_vct()