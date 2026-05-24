"""
PlayerMaker XLSX Parser.

Legge i file Excel esportati dalla piattaforma PlayerMaker
(dashboard.playermaker.co.uk) e li converte in strutture dati
normalizzate pronte per l'inserimento nel DB.

Struttura XLSX PlayerMaker:
- Righe 1-6: header/metadati (ignorati)
- Riga 7:    intestazioni colonne (175 colonne)
- Riga 8+:   dati (una riga = un giocatore in una sessione)

Ogni sessione ha più righe (una per giocatore partecipante).
Le righe sono raggruppate per 'Session Id'.
"""

from __future__ import annotations

import io
import logging
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Optional

logger = logging.getLogger(__name__)

# ── Costanti ──────────────────────────────────────────────────────────────────

# Numero di riga (1-based, come nell'XML Excel) dell'header nell'XLSX PlayerMaker
# Nelle righe 1-6 ci sono i metadati (***), la riga 7 è vuota/assente, la riga 8 è l'header
_PM_HEADER_ROW = 8

# Namespace XML usato nei file XLSX
_NS = {"ns": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}

# Mappatura Session Type PlayerMaker → SessionType piattaforma
_SESSION_TYPE_MAP: dict[str, str] = {
    "training": "TRAINING",
    "match": "MATCH",
    "friendly": "FRIENDLY",
    "recovery": "RECOVERY",
    "game": "MATCH",
    "official": "MATCH",
}

# Mappatura Intensity PlayerMaker → SessionIntensity piattaforma
_INTENSITY_MAP: dict[str, str] = {
    "high": "HIGH",
    "medium": "MEDIUM",
    "low": "LOW",
}

# Mappatura Dominant Leg → DominantFoot
_FOOT_MAP: dict[str, str] = {
    "right": "RIGHT",
    "left": "LEFT",
    "both": "BOTH",
}

# Mappatura Position Category → PlayerRole
_ROLE_MAP: dict[str, str] = {
    "goalkeepers": "GK",
    "goalkeeper": "GK",
    "defenders": "DF",
    "defender": "DF",
    "midfielders": "MF",
    "midfielder": "MF",
    "forwards": "FW",
    "forward": "FW",
    "striker": "FW",
    "winger": "FW",
    "attacker": "FW",
}

# Mappa colonna PlayerMaker → chiave metric_catalog (pm_*)
# Usa None per le colonne gestite direttamente (session/player data)
COLUMN_TO_METRIC: dict[str, Optional[str]] = {
    # Metadati sessione → gestiti direttamente
    "Season":                    None,
    "Date":                      None,
    "Day":                       None,
    "Session Id":                None,
    "Session Type":              None,
    "Phase Id":                  None,
    "Phase Type":                None,
    "Tag":                       None,
    "Phase Start Time":          None,
    "Phase Duration (min)":      None,
    "Match Opponent":            None,
    "Match Competition":         None,
    "Match Venue":               None,
    "Participated Players":      None,
    "Format":                    None,
    "Intensity":                 None,
    "Field Size(m)":             None,
    # Anagrafica giocatore → gestiti direttamente
    "Player Name":               None,
    "Age Group":                 None,
    "Player Type":               None,
    "Dominant Leg":              None,
    "Height (cm)":               None,
    "Weight (Kg)":               None,
    "Date of Birth":             None,
    "Year of Birth":             None,
    "Position Category":         None,
    "Position":                  None,
    "Player Participation Time (min)": None,
    "Player Id":                 None,
    # Metriche tecniche → metric_catalog
    "Total Touches (#)":                                    "pm_touches_total",
    "Left Leg Touches (#)":                                 "pm_touches_left",
    "Right Leg Touches (#)":                                "pm_touches_right",
    "Touches per min (#/min)":                              "pm_touches_per_min",
    "Releases (#)":                                         "pm_releases_total",
    "Releases Left (#)":                                    "pm_releases_left",
    "Releases Right (#)":                                   "pm_releases_right",
    "Releases per min (#/min)":                             "pm_releases_per_min",
    "RV Zone 1 [0-5( m/s)]":                               "pm_rv_zone_1",
    "RV Zone 2 [5-10( m/s)]":                              "pm_rv_zone_2",
    "RV Zone 3 [10-15( m/s)]":                             "pm_rv_zone_3",
    "RV Zone 4 [15-20( m/s)]":                             "pm_rv_zone_4",
    "RV Zone 5 [20-25( m/s)]":                             "pm_rv_zone_5",
    "RV Zone 6 [> 25( m/s)]":                              "pm_rv_zone_6",
    "Total Possessions (#)":                                "pm_possessions_total",
    "One-Touch (#)":                                        "pm_one_touch_total",
    "One-Touch Left (#)":                                   "pm_one_touch_left",
    "One-Touch Right (#)":                                  "pm_one_touch_right",
    "Short Possessions (#)":                                "pm_possessions_short",
    "Average Time on the ball - Short Possessions (sec)":   "pm_time_short_avg_sec",
    "Long possessions (#)":                                 "pm_possessions_long",
    "Average Time on the ball - Long Possessions (sec)":    "pm_time_long_avg_sec",
    "Total time on the ball (sec)":                         "pm_time_on_ball_sec",
    "Successfull passes (#)":                               "pm_passes_successful",
    "Lost Possessions (#)":                                 "pm_possessions_lost",
    "Regains (#)":                                          "pm_regains",
    # GPS fisico
    "Top Speed (m/s)":                                      None,  # → top_speed_ms in training_session
    "Distance Covered (m)":                                 None,  # → distance_m in training_session
    "Work Rate (m/min)":                                    "pm_work_rate",
    "HID Covered (m) Zone 1 [> 5.5(m/s)]":                 "pm_hid_m",
    "HID per min (m/min)":                                  "pm_hid_per_min",
    "SD Covered (m) [> 7.0(m/s)]":                         "pm_sd_m",
    "SD per min (m/min)":                                   "pm_sd_per_min",
    "Sprint Count (#)":                                     None,  # → sprints_count in training_session
    "Speed Zone - Distance Covered (m) Zone 1 [0-1.5(m/s)]":   "pm_speed_zone_1_m",
    "Speed Zone - Distance Covered (m) Zone 2 [1.5-2(m/s)]":   "pm_speed_zone_2_m",
    "Speed Zone - Distance Covered (m) Zone 3 [2-3(m/s)]":     "pm_speed_zone_3_m",
    "Speed Zone - Distance Covered (m) Zone 4 [3-4(m/s)]":     "pm_speed_zone_4_m",
    "Speed Zone - Distance Covered (m) Zone 5 [4-5.5(m/s)]":   "pm_speed_zone_5_m",
    "Speed Zone - Distance Covered (m) Zone 6 [5.5-7(m/s)]":   "pm_speed_zone_6_m",
    "Speed Zone - Distance Covered (m) Zone 7 [> 7(m/s)]":     "pm_speed_zone_7_m",
    "Intense Speed Changes Acc/Decl actions (#) [> 3.0(m/s^2)]": "pm_intense_acc_decl",
    "Intense Speed Changes Acc/Decl actions per min (#/min)":    "pm_intense_acc_decl_pm",
    "Horizontal Acc Zones (#) Zone 1 [0-0.4(m/s^2)]":    "pm_acc_zone_1",
    "Horizontal Acc Zones (#) Zone 2 [0.4-0.9(m/s^2)]":  "pm_acc_zone_2",
    "Horizontal Acc Zones (#) Zone 3 [0.9-1.5(m/s^2)]":  "pm_acc_zone_3",
    "Horizontal Acc Zones (#) Zone 4 [1.5-2(m/s^2)]":    "pm_acc_zone_4",
    "Horizontal Acc Zones (#) Zone 5 [2-3(m/s^2)]":      "pm_acc_zone_5",
    "Horizontal Acc Zones (#) Zone 6 [> 3(m/s^2)]":      "pm_acc_zone_6",
    "Horizontal Decl Zones (#) Zone 1 [0-0.6(m/s^2)]":   "pm_decl_zone_1",
    "Horizontal Decl Zones (#) Zone 2 [0.6-1.1(m/s^2)]": "pm_decl_zone_2",
    "Horizontal Decl Zones (#) Zone 3 [1.1-1.6(m/s^2)]": "pm_decl_zone_3",
    "Horizontal Decl Zones (#) Zone 4 [1.6-2.2(m/s^2)]": "pm_decl_zone_4",
    "Horizontal Decl Zones (#) Zone 5 [2.2-3(m/s^2)]":   "pm_decl_zone_5",
    "Horizontal Decl Zones (#) Zone 6 [> 3(m/s^2)]":     "pm_decl_zone_6",
    # Distanza per zona acc/decl → non nel catalog (troppo granulare, skip)
    "Horizontal Acc Zones - Distance Covered (m) Zone 1 [0-0.4(m/s^2)]":   None,
    "Horizontal Acc Zones - Distance Covered (m) Zone 2 [0.4-0.9(m/s^2)]": None,
    "Horizontal Acc Zones - Distance Covered (m) Zone 3 [0.9-1.5(m/s^2)]": None,
    "Horizontal Acc Zones - Distance Covered (m) Zone 4 [1.5-2(m/s^2)]":   None,
    "Horizontal Acc Zones - Distance Covered (m) Zone 5 [2-3(m/s^2)]":     None,
    "Horizontal Acc Zones - Distance Covered (m) Zone 6 [> 3(m/s^2)]":     None,
    "Horizontal Decl Zones - Distance Covered (m) Zone 1 [0-0.6(m/s^2)]":  None,
    "Horizontal Decl Zones - Distance Covered (m) Zone 2 [0.6-1.1(m/s^2)]":None,
    "Horizontal Decl Zones - Distance Covered (m) Zone 3 [1.1-1.6(m/s^2)]":None,
    "Horizontal Decl Zones - Distance Covered (m) Zone 4 [1.6-2.2(m/s^2)]":None,
    "Horizontal Decl Zones - Distance Covered (m) Zone 5 [2.2-3(m/s^2)]":  None,
    "Horizontal Decl Zones - Distance Covered (m) Zone 6 [> 3(m/s^2)]":    None,
    # Ricezioni
    "Receives (#)":        "pm_receives_total",
    "Receives Left (#)":   "pm_receives_left",
    "Receives Right (#)":  "pm_receives_right",
    # Release velocity statistics
    "Release Velocity Min (m/s)":       "pm_release_vel_min",
    "Release Velocity Max (m/s)":       "pm_release_vel_max",
    "Release Velocity Avg (m/s)":       "pm_release_vel_avg",
    "Release Velocity Min Left (m/s)":  "pm_release_vel_min_left",
    "Release Velocity Max Left (m/s)":  "pm_release_vel_max_left",
    "Release Velocity Avg Left (m/s)":  "pm_release_vel_avg_left",
    "Release Velocity Min Right (m/s)": "pm_release_vel_min_right",
    "Release Velocity Max Right (m/s)": "pm_release_vel_max_right",
    "Release Velocity Avg Right (m/s)": "pm_release_vel_avg_right",
    # Biomeccanica overall
    "Overall Contact Duration - Left Mean (sec)":     "pm_contact_dur_l_mean",
    "Overall Contact Duration - Left std (sec)":      None,
    "Overall Contact Duration - Right Mean (sec)":    "pm_contact_dur_r_mean",
    "Overall Contact Duration - Right std (sec)":     None,
    "Overall Contact Duration - Symmetry Indx (%)":   "pm_contact_dur_symmetry",
    "Overall Flight Duration - Left Mean (sec)":      "pm_flight_dur_l_mean",
    "Overall Flight Duration - Left std (sec)":       None,
    "Overall Flight Duration - Right Mean (sec)":     "pm_flight_dur_r_mean",
    "Overall Flight Duration - Right std (sec)":      None,
    "Overall Flight Duration - Symmetry Indx (%)":    "pm_flight_dur_symmetry",
    "Overall Flight Ratio - Left Mean":               "pm_flight_ratio_l",
    "Overall Flight Ratio - Left std":                None,
    "Overall Flight Ratio - Right Mean":              "pm_flight_ratio_r",
    "Overall Flight Ratio - Right std":               None,
    "Overall Flight Ratio - Symmetry Index (%)":      "pm_flight_ratio_symmetry",
    "Overall Stride Length Left Mean (cm)":           "pm_stride_len_l_mean",
    "Overall Stride Length Left std (cm)":            None,
    "Overall Stride Length Right Mean (cm)":          "pm_stride_len_r_mean",
    "Overall Stride Length Right std (cm)":           None,
    "Overall Stride Length Symmetry Index (%)":       "pm_stride_len_symmetry",
    "Overall Cadence (steps/min)":                    "pm_cadence",
    "Overall Total Steps (#)":                        "pm_total_steps",
    # Biomeccanica HID
    "HID Contact Duration Left Mean (sec)":           None,
    "HID Contact Duration Left std (sec)":            None,
    "HID Contact Duration Right Mean (sec)":          None,
    "HID Contact Duration Right std (sec)":           None,
    "HID Contact Duration Symmetry Index (%)":        "pm_hid_contact_symmetry",
    "HID Flight Duration Left Mean (sec)":            None,
    "HID Flight Duration Left std (sec)":             None,
    "HID Flight Duration Right Mean (sec)":           None,
    "HID Flight Duration Right std (sec)":            None,
    "HID Flight Duration Symmetry Index (%)":         "pm_hid_flight_symmetry",
    "HID Flight Ratio - Left Mean":                   None,
    "HID Flight Ratio - Left std":                    None,
    "HID Flight Ratio - Right Mean":                  None,
    "HID Flight Ratio - Right std":                   None,
    "HID Flight Ratio Symmetry Index (%)":            None,
    "HID Stride Length Left Mean (cm)":               "pm_hid_stride_l_mean",
    "HID Stride Length Left std (cm)":                None,
    "HID Stride Length Right Mean (cm)":              "pm_hid_stride_r_mean",
    "HID Stride Length Right std (cm)":               None,
    "HID Stride Length Symmetry Index (%)":           "pm_hid_stride_symmetry",
    "HID Total Steps (#)":                            "pm_hid_steps",
    # Biomeccanica Sprint
    "Sprint Contact Duration Left Mean (sec)":        None,
    "Sprint Contact Duration Left std (sec)":         None,
    "Sprint Contact Duration Right Mean (sec)":       None,
    "Sprint Contact Duration Right std (sec)":        None,
    "Sprint Contact Duration Symmetry Index (%)":     "pm_sprint_contact_sym",
    "Sprint Flight Duration Left Mean (sec)":         None,
    "Sprint Flight Duration Left std (sec)":          None,
    "Sprint Flight Duration Right Mean (sec)":        None,
    "Sprint Flight Duration Right std (sec)":         None,
    "Sprint Flight Duration Symmetry Index (%)":      "pm_sprint_flight_symmetry",
    "Sprint Flight Ratio - Left Mean":                None,
    "Sprint Flight Ratio - Left std":                 None,
    "Sprint Flight Ratio - Right Mean":               None,
    "Sprint Flight Ratio - Right std":                None,
    "Sprint Flight Ratio Symmetry Index (%)":         None,
    "Sprint Stride Length Left Mean (cm)":            "pm_sprint_stride_l_mean",
    "Sprint Stride Length Left std (cm)":             None,
    "Sprint Stride Length Right Mean (cm)":           "pm_sprint_stride_r_mean",
    "Sprint Stride Length Right std (cm)":            None,
    "Sprint Stride Length Symmetry Index (%)":        "pm_sprint_stride_symmetry",
    "Sprint Total Steps (#)":                         "pm_sprint_steps",
    # Release Index
    "Release Index Beta - Total": "pm_release_index_beta",
    "Release Index Beta - L":     "pm_release_index_beta_l",
    "Release Index Beta - R":     "pm_release_index_beta_r",
}


# ── Dataclasses output ────────────────────────────────────────────────────────

@dataclass
class PMPlayerRow:
    """Dati di un singolo giocatore in una sessione."""
    # Identificazione
    pm_player_id: str             # Player Id PlayerMaker (usato come external_id)
    player_name: str              # "E. Bettinelli"
    age_group: str                # "First Team", "U19", ecc.
    player_type: str              # "Team" / "Individual"
    dominant_leg: str             # "Right" / "Left"
    height_cm: Optional[float]
    weight_kg: Optional[float]
    date_of_birth: Optional[date]
    year_of_birth: Optional[int]
    position_category: str        # "Defenders", "Midfielders", ecc.
    position: str                 # "Center Back", "Striker", ecc.
    # Partecipazione
    participation_min: Optional[float]
    # GPS diretti (per aggiornare training_session)
    top_speed_ms: Optional[float]
    distance_m: Optional[float]
    sprints_count: Optional[int]
    # Metriche EAV → dict metric_key: value
    metrics: dict[str, float] = field(default_factory=dict)


@dataclass
class PMSession:
    """Sessione PlayerMaker con tutti i giocatori."""
    pm_session_id: str
    season: str
    session_date: datetime
    session_type: str             # normalizzato: TRAINING / MATCH / ecc.
    phase_type: str               # "Full Training", ecc.
    tag: str
    duration_min: Optional[int]
    match_opponent: Optional[str]
    match_competition: Optional[str]
    match_venue: Optional[str]
    participated_players: Optional[int]
    intensity: Optional[str]      # normalizzato: HIGH / MEDIUM / LOW
    field_size_m: Optional[str]
    age_group: str                # da prima riga
    players: list[PMPlayerRow] = field(default_factory=list)


# ── Logica di parsing ─────────────────────────────────────────────────────────

def _col_letter_to_idx(col: str) -> int:
    """Converte lettera colonna Excel (A, B, ..., Z, AA, AB...) in indice 0-based."""
    idx = 0
    for ch in col.upper():
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def _parse_cell_ref(ref: str) -> tuple[int, int]:
    """Estrae (col_idx, row_idx_1based) da un riferimento come 'AB12'."""
    col_str = ""
    row_str = ""
    for ch in ref:
        if ch.isalpha():
            col_str += ch
        else:
            row_str += ch
    return _col_letter_to_idx(col_str), int(row_str)


def _excel_serial_to_date(serial: Any) -> Optional[datetime]:
    """Converte il numero seriale Excel in datetime."""
    try:
        s = float(serial)
        # Base Excel: 30 dicembre 1899 (Excel tratta il 1900 come bisestile)
        return datetime(1899, 12, 30) + timedelta(days=s)
    except (TypeError, ValueError):
        return None


def _parse_value(raw: Any) -> Optional[float]:
    """Converte un valore grezzo in float, restituisce None per N/A o vuoti."""
    if raw is None or raw == "" or str(raw).strip().upper() in ("N/A", "NA", "-", "***"):
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def _read_xlsx_rows(file_bytes: bytes) -> tuple[list[str], list[list[Any]]]:
    """
    Legge un file XLSX PlayerMaker usando solo librerie stdlib.

    Restituisce (headers, data_rows) dove:
    - headers: lista di stringhe (riga 7, indice 6)
    - data_rows: lista di righe come lista di valori (dal row 8 in poi)
    """
    z = zipfile.ZipFile(io.BytesIO(file_bytes))

    # Leggi shared strings
    with z.open("xl/sharedStrings.xml") as f:
        tree = ET.parse(f)
        shared_strings: list[str] = []
        for si in tree.findall(".//ns:si", _NS):
            # Concatena tutti i segmenti di testo nel <si>
            text = "".join(t.text or "" for t in si.findall(".//ns:t", _NS))
            shared_strings.append(text)

    # Leggi il worksheet
    with z.open("xl/worksheets/sheet1.xml") as f:
        ws_tree = ET.parse(f)

    rows_map: dict[int, dict[int, Any]] = {}

    for row_el in ws_tree.findall(".//ns:row", _NS):
        r_num = int(row_el.get("r", 0))
        cols: dict[int, Any] = {}
        for c in row_el.findall("ns:c", _NS):
            ref = c.get("r", "")
            col_idx, _ = _parse_cell_ref(ref)
            t = c.get("t", "")
            v_el = c.find("ns:v", _NS)
            if v_el is not None and v_el.text is not None:
                if t == "s":
                    cols[col_idx] = shared_strings[int(v_el.text)]
                elif t in ("b",):
                    cols[col_idx] = bool(int(v_el.text))
                else:
                    cols[col_idx] = v_el.text
            else:
                cols[col_idx] = None
        rows_map[r_num] = cols

    # Header = riga 8 (1-based, come nell'XML Excel)
    header_row_num = _PM_HEADER_ROW
    header_map = rows_map.get(header_row_num, {})
    max_col = max(header_map.keys(), default=0) + 1
    headers = [header_map.get(i) for i in range(max_col)]

    # Data rows = tutte le righe successive
    data_rows: list[list[Any]] = []
    for r_num in sorted(rows_map.keys()):
        if r_num <= header_row_num:
            continue
        row_map = rows_map[r_num]
        row = [row_map.get(i) for i in range(max_col)]
        # Salta righe completamente vuote o con soli ***
        non_null = [v for v in row if v is not None and str(v).strip() not in ("", "***")]
        if non_null:
            data_rows.append(row)

    return headers, data_rows


def parse_playermaker_xlsx(file_bytes: bytes) -> list[PMSession]:
    """
    Entry point principale del parser.

    Args:
        file_bytes: Contenuto binario del file XLSX PlayerMaker

    Returns:
        Lista di PMSession, ognuna con la lista di PMPlayerRow dei giocatori
    """
    headers, data_rows = _read_xlsx_rows(file_bytes)

    # Crea indice colonna → nome header
    col_names = {i: (headers[i] or "") for i in range(len(headers))}

    # Crea indice nome header → indice colonna
    name_to_col: dict[str, int] = {v: k for k, v in col_names.items() if v}

    def get(row: list, col_name: str) -> Any:
        idx = name_to_col.get(col_name)
        if idx is None or idx >= len(row):
            return None
        return row[idx]

    sessions: dict[str, PMSession] = {}

    for row in data_rows:
        pm_session_id = str(get(row, "Session Id") or "").strip()
        if not pm_session_id or pm_session_id == "***":
            continue

        # ── Crea sessione se non esiste ──────────────────────────────────
        if pm_session_id not in sessions:
            raw_date = get(row, "Date")
            session_dt = _excel_serial_to_date(raw_date)
            if session_dt is None:
                logger.warning(f"Sessione {pm_session_id}: data non valida '{raw_date}', skip")
                continue

            raw_type = str(get(row, "Session Type") or "").strip().lower()
            session_type = _SESSION_TYPE_MAP.get(raw_type, "TRAINING")

            raw_intensity = str(get(row, "Intensity") or "").strip().lower()
            intensity = _INTENSITY_MAP.get(raw_intensity)

            raw_duration = get(row, "Phase Duration (min)")
            duration_min = int(float(raw_duration)) if _parse_value(raw_duration) is not None else None

            participated = get(row, "Participated Players")
            n_players = int(float(participated)) if _parse_value(participated) is not None else None

            sessions[pm_session_id] = PMSession(
                pm_session_id=pm_session_id,
                season=str(get(row, "Season") or "").strip(),
                session_date=session_dt,
                session_type=session_type,
                phase_type=str(get(row, "Phase Type") or "").strip(),
                tag=str(get(row, "Tag") or "").strip(),
                duration_min=duration_min,
                match_opponent=str(get(row, "Match Opponent") or "").strip() or None,
                match_competition=str(get(row, "Match Competition") or "").strip() or None,
                match_venue=str(get(row, "Match Venue") or "").strip() or None,
                participated_players=n_players,
                intensity=intensity,
                field_size_m=str(get(row, "Field Size(m)") or "").strip() or None,
                age_group=str(get(row, "Age Group") or "").strip(),
            )

        session = sessions[pm_session_id]

        # ── Dati giocatore ───────────────────────────────────────────────
        pm_player_id = str(get(row, "Player Id") or "").strip()
        if not pm_player_id:
            continue

        player_name = str(get(row, "Player Name") or "").strip()
        raw_dob = get(row, "Date of Birth")
        dob: Optional[date] = None
        if raw_dob and str(raw_dob).strip().upper() not in ("N/A", ""):
            parsed_dt = _excel_serial_to_date(raw_dob)
            if parsed_dt:
                dob = parsed_dt.date()

        raw_yob = get(row, "Year of Birth")
        yob = int(float(raw_yob)) if _parse_value(raw_yob) is not None else None

        raw_pos_cat = str(get(row, "Position Category") or "").strip()

        player = PMPlayerRow(
            pm_player_id=pm_player_id,
            player_name=player_name,
            age_group=str(get(row, "Age Group") or "").strip(),
            player_type=str(get(row, "Player Type") or "").strip(),
            dominant_leg=str(get(row, "Dominant Leg") or "").strip(),
            height_cm=_parse_value(get(row, "Height (cm)")),
            weight_kg=_parse_value(get(row, "Weight (Kg)")),
            date_of_birth=dob,
            year_of_birth=yob,
            position_category=raw_pos_cat,
            position=str(get(row, "Position") or "").strip(),
            participation_min=_parse_value(get(row, "Player Participation Time (min)")),
            top_speed_ms=_parse_value(get(row, "Top Speed (m/s)")),
            distance_m=_parse_value(get(row, "Distance Covered (m)")),
            sprints_count=int(v) if (v := _parse_value(get(row, "Sprint Count (#)"))) is not None else None,
        )

        # ── Metriche EAV ─────────────────────────────────────────────────
        for col_name, metric_key in COLUMN_TO_METRIC.items():
            if metric_key is None:
                continue
            val = _parse_value(get(row, col_name))
            if val is not None:
                player.metrics[metric_key] = val

        session.players.append(player)

    result = list(sessions.values())
    logger.info(
        f"PlayerMaker parser: {len(result)} sessioni, "
        f"{sum(len(s.players) for s in result)} righe giocatore"
    )
    return result


def normalize_player_name(full_name: str) -> tuple[str, str]:
    """
    Estrae first_name e last_name da un nome PlayerMaker.

    PlayerMaker usa il formato "E. Bettinelli" (iniziale.Cognome).
    Se il formato è diverso usa il primo token come first_name e il resto come last_name.

    Returns:
        (first_name, last_name)
    """
    parts = full_name.strip().split()
    if len(parts) == 0:
        return ("Unknown", "Unknown")
    if len(parts) == 1:
        return (parts[0], parts[0])
    # Prima parte: può essere "E." o "Eduardo"
    return (parts[0].rstrip("."), " ".join(parts[1:]))


def map_role(position_category: str) -> str:
    """Mappa Position Category PlayerMaker → PlayerRole."""
    return _ROLE_MAP.get(position_category.lower().strip(), "MF")


def map_dominant_foot(dominant_leg: str) -> str:
    """Mappa Dominant Leg PlayerMaker → DominantFoot."""
    return _FOOT_MAP.get(dominant_leg.lower().strip(), "RIGHT")
