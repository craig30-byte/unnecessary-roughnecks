import json
from datetime import datetime, timezone
from espn_api.football import League

# --- PLAYOFF CONFIGURATION ---
YEAR = 2026
CURRENT_WEEK = 14  # Change to 15 for Semis, 16 for Finals

PERMIAN_ID = 2005726917
POWDER_ID = 1251168238

# Cross-division matchups: (Label, Left Team Name, Left Div, Right Team Name, Right Div)
MATCHUPS = [
    ("M1", "Dylan's Team", "Permian", "Andrea's Astounding Team", "Powder River"),
    ("M2", "Ledger Legends", "Powder River", "The Wildcatters", "Permian"),
    ("M3", "Jessica's Scary Team", "Powder River", "Obi-Juan", "Permian"),
    ("M4", "Golden Eagles", "Permian", "Robert's Roustabouts", "Powder River"),
]

SLOT_ORDER = ["QB", "RB", "WR", "TE", "FLX", "D/ST", "K"]


def normalize_slot(slot):
    if slot in ("RB/WR/TE", "OP", "FLEX"):
        return "FLX"
    return slot


def extract_league_data(league_id, week):
    league = League(league_id=league_id, year=YEAR)
    box_scores = league.box_scores(week)
    teams_data = {}

    for box in box_scores:
        for side in ("home", "away"):
            team = getattr(box, f"{side}_team")
            if not team:
                continue
            lineup = getattr(box, f"{side}_lineup")
            score = getattr(box, f"{side}_score")
            projected = getattr(box, f"{side}_projected")

            starters = []
            bench = []
            for p in lineup:
                slot = normalize_slot(p.slot_position)
                player_obj = {
                    "name": p.name,
                    "slot": slot,
                    "points": round(p.points, 2),
                    "projected": round(p.projected_points, 2),
                    "pro_team": getattr(p, "proTeam", ""),
                }
                if slot in ("BE", "IR"):
                    bench.append(player_obj)
                else:
                    starters.append(player_obj)

            # Sort starters in standard ESPN order
            starters.sort(
                key=lambda x: SLOT_ORDER.index(x["slot"])
                if x["slot"] in SLOT_ORDER
                else 99
            )

            teams_data[team.team_name.strip().lower()] = {
                "name": team.team_name.strip(),
                "score": round(score, 2),
                "projected": round(projected, 2),
                "starters": starters,
                "bench": bench,
            }

    return teams_data


def find_team(all_teams, target_name):
    target = target_name.strip().lower()
    if target in all_teams:
        return all_teams[target]
    for key, val in all_teams.items():
        if target in key or key in target:
            return val
    return {"name": target_name, "score": 0.0, "projected": 0.0, "starters": [], "bench": []}


def main():
    permian = extract_league_data(PERMIAN_ID, CURRENT_WEEK)
    powder = extract_league_data(POWDER_ID, CURRENT_WEEK)
    all_teams = {**permian, **powder}

    output = {
        "week": CURRENT_WEEK,
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "matchups": [],
    }

    for label, left_name, left_div, right_name, right_div in MATCHUPS:
        left = find_team(all_teams, left_name)
        right = find_team(all_teams, right_name)
        output["matchups"].append({
            "id": label,
            "left": {**left, "division": left_div},
            "right": {**right, "division": right_div},
        })

    with open("live_scores.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print("live_scores.json updated successfully.")


if __name__ == "__main__":
    main()
