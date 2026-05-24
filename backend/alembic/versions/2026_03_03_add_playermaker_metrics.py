"""add_playermaker_metrics_to_catalog

Revision ID: 2026_03_03_playermaker
Revises: 2025_11_16_questionnaires
Create Date: 2026-03-03 00:00:00.000000

Aggiunge ~80 metriche PlayerMaker al MetricCatalog:
- technical: tocchi, possessi, release velocity
- physical_advanced: HID, speed zones, acc/decl zones
- biomechanics: contact/flight/stride/symmetry (overall, HID, sprint)
"""
from alembic import op

revision = "2026_03_03_playermaker"
down_revision = "2025_11_16_questionnaires"
branch_labels = None
depends_on = None

# Prefisso pm_ identifica tutte le metriche PlayerMaker
_METRICS = [
    # ── TECHNICAL: tocchi pallone ──────────────────────────────────────────
    ("pm_touches_total",         "technical", "Tocchi totali",                      "#",        0, 500, "up_is_better",   "Touches Total"),
    ("pm_touches_left",          "technical", "Tocchi piede sinistro",               "#",        0, 500, "neutral",        "Touches Left"),
    ("pm_touches_right",         "technical", "Tocchi piede destro",                 "#",        0, 500, "neutral",        "Touches Right"),
    ("pm_touches_per_min",       "technical", "Tocchi al minuto",                   "#/min",    0,  20, "up_is_better",   "Touches/min"),
    ("pm_releases_total",        "technical", "Rilasci totali",                      "#",        0, 500, "neutral",        "Releases Total"),
    ("pm_releases_left",         "technical", "Rilasci piede sinistro",              "#",        0, 300, "neutral",        "Releases Left"),
    ("pm_releases_right",        "technical", "Rilasci piede destro",                "#",        0, 300, "neutral",        "Releases Right"),
    ("pm_releases_per_min",      "technical", "Rilasci al minuto",                  "#/min",    0,  15, "neutral",        "Releases/min"),
    # ── TECHNICAL: possessi ───────────────────────────────────────────────
    ("pm_possessions_total",     "technical", "Possessi totali",                     "#",        0, 300, "up_is_better",   "Total Possessions"),
    ("pm_one_touch_total",       "technical", "Possessi one-touch",                  "#",        0, 200, "neutral",        "One-Touch"),
    ("pm_one_touch_left",        "technical", "One-touch piede sinistro",            "#",        0, 150, "neutral",        "One-Touch Left"),
    ("pm_one_touch_right",       "technical", "One-touch piede destro",              "#",        0, 150, "neutral",        "One-Touch Right"),
    ("pm_possessions_short",     "technical", "Possessi brevi",                      "#",        0, 200, "neutral",        "Short Possessions"),
    ("pm_possessions_long",      "technical", "Possessi lunghi",                     "#",        0, 100, "neutral",        "Long Possessions"),
    ("pm_time_on_ball_sec",      "technical", "Tempo totale col pallone (sec)",      "sec",      0, 600, "up_is_better",   "Time on Ball"),
    ("pm_time_short_avg_sec",    "technical", "Tempo medio possessi brevi (sec)",    "sec",      0,  10, "neutral",        "Time Short Possession"),
    ("pm_time_long_avg_sec",     "technical", "Tempo medio possessi lunghi (sec)",   "sec",      0,  30, "neutral",        "Time Long Possession"),
    ("pm_passes_successful",     "technical", "Passaggi riusciti",                   "#",        0, 300, "up_is_better",   "Successful Passes"),
    ("pm_possessions_lost",      "technical", "Possessi persi",                      "#",        0, 100, "down_is_better", "Lost Possessions"),
    ("pm_regains",               "technical", "Palloni recuperati",                  "#",        0, 100, "up_is_better",   "Regains"),
    ("pm_receives_total",        "technical", "Ricezioni totali",                    "#",        0, 300, "neutral",        "Receives Total"),
    ("pm_receives_left",         "technical", "Ricezioni piede sinistro",            "#",        0, 200, "neutral",        "Receives Left"),
    ("pm_receives_right",        "technical", "Ricezioni piede destro",              "#",        0, 200, "neutral",        "Receives Right"),
    # ── TECHNICAL: velocità di rilascio (zone) ───────────────────────────
    ("pm_rv_zone_1",             "technical", "Release velocity zone 1 (0-5 m/s)",   "#",       0, 200, "neutral",        "RV Zone 1"),
    ("pm_rv_zone_2",             "technical", "Release velocity zone 2 (5-10 m/s)",  "#",       0, 200, "neutral",        "RV Zone 2"),
    ("pm_rv_zone_3",             "technical", "Release velocity zone 3 (10-15 m/s)", "#",       0, 100, "neutral",        "RV Zone 3"),
    ("pm_rv_zone_4",             "technical", "Release velocity zone 4 (15-20 m/s)", "#",       0,  50, "neutral",        "RV Zone 4"),
    ("pm_rv_zone_5",             "technical", "Release velocity zone 5 (20-25 m/s)", "#",       0,  30, "neutral",        "RV Zone 5"),
    ("pm_rv_zone_6",             "technical", "Release velocity zone 6 (>25 m/s)",   "#",       0,  20, "up_is_better",   "RV Zone 6"),
    # ── TECHNICAL: statistiche velocità di rilascio ───────────────────────
    ("pm_release_vel_min",       "technical", "Velocità min rilascio totale (m/s)",  "m/s",     0,  40, "neutral",        "Release Vel Min"),
    ("pm_release_vel_max",       "technical", "Velocità max rilascio totale (m/s)",  "m/s",     0,  40, "up_is_better",   "Release Vel Max"),
    ("pm_release_vel_avg",       "technical", "Velocità media rilascio totale (m/s)","m/s",     0,  40, "up_is_better",   "Release Vel Avg"),
    ("pm_release_vel_min_left",  "technical", "Velocità min rilascio sx (m/s)",      "m/s",     0,  40, "neutral",        "Release Vel Min L"),
    ("pm_release_vel_max_left",  "technical", "Velocità max rilascio sx (m/s)",      "m/s",     0,  40, "up_is_better",   "Release Vel Max L"),
    ("pm_release_vel_avg_left",  "technical", "Velocità media rilascio sx (m/s)",    "m/s",     0,  40, "neutral",        "Release Vel Avg L"),
    ("pm_release_vel_min_right", "technical", "Velocità min rilascio dx (m/s)",      "m/s",     0,  40, "neutral",        "Release Vel Min R"),
    ("pm_release_vel_max_right", "technical", "Velocità max rilascio dx (m/s)",      "m/s",     0,  40, "up_is_better",   "Release Vel Max R"),
    ("pm_release_vel_avg_right", "technical", "Velocità media rilascio dx (m/s)",    "m/s",     0,  40, "neutral",        "Release Vel Avg R"),
    ("pm_release_index_beta",    "technical", "Release Index Beta totale",           "score",   0, 100, "up_is_better",   "Release Index Beta"),
    ("pm_release_index_beta_l",  "technical", "Release Index Beta sinistro",         "score",   0, 100, "neutral",        "Release Index Beta L"),
    ("pm_release_index_beta_r",  "technical", "Release Index Beta destro",           "score",   0, 100, "neutral",        "Release Index Beta R"),
    # ── PHYSICAL ADVANCED: GPS avanzato ──────────────────────────────────
    ("pm_work_rate",             "physical_advanced", "Work rate (m/min)",           "m/min",   0, 200, "up_is_better",   "Work Rate"),
    ("pm_hid_m",                 "physical_advanced", "High intensity dist >5.5 m/s","m",       0,2000, "up_is_better",  "HID (>5.5 m/s)"),
    ("pm_hid_per_min",           "physical_advanced", "HID al minuto",               "m/min",   0,  30, "up_is_better",   "HID/min"),
    ("pm_sd_m",                  "physical_advanced", "Sprint distance >7.0 m/s",    "m",       0, 800, "neutral",        "Sprint Distance"),
    ("pm_sd_per_min",            "physical_advanced", "Sprint distance al minuto",   "m/min",   0,  15, "neutral",        "Sprint Dist/min"),
    # ── PHYSICAL ADVANCED: speed zones (distanza per fascia) ─────────────
    ("pm_speed_zone_1_m",        "physical_advanced", "Distanza zona vel 1 (0-1.5 m/s)",   "m", 0, 5000, "neutral", "Speed Z1 0-1.5"),
    ("pm_speed_zone_2_m",        "physical_advanced", "Distanza zona vel 2 (1.5-2 m/s)",   "m", 0, 3000, "neutral", "Speed Z2 1.5-2"),
    ("pm_speed_zone_3_m",        "physical_advanced", "Distanza zona vel 3 (2-3 m/s)",     "m", 0, 3000, "neutral", "Speed Z3 2-3"),
    ("pm_speed_zone_4_m",        "physical_advanced", "Distanza zona vel 4 (3-4 m/s)",     "m", 0, 2000, "neutral", "Speed Z4 3-4"),
    ("pm_speed_zone_5_m",        "physical_advanced", "Distanza zona vel 5 (4-5.5 m/s)",   "m", 0, 1500, "neutral", "Speed Z5 4-5.5"),
    ("pm_speed_zone_6_m",        "physical_advanced", "Distanza zona vel 6 (5.5-7 m/s)",   "m", 0,  800, "up_is_better", "Speed Z6 5.5-7"),
    ("pm_speed_zone_7_m",        "physical_advanced", "Distanza zona vel 7 (>7 m/s)",      "m", 0,  500, "up_is_better", "Speed Z7 >7"),
    # ── PHYSICAL ADVANCED: accelerazioni/decelerazioni ───────────────────
    ("pm_intense_acc_decl",      "physical_advanced", "Acc/decl intense >3.0 m/s²",  "#",       0, 100, "neutral",        "Intense Acc/Decl"),
    ("pm_intense_acc_decl_pm",   "physical_advanced", "Acc/decl intense per min",    "#/min",   0,   5, "neutral",        "Intense Acc/Decl/min"),
    ("pm_acc_zone_1",            "physical_advanced", "Acc zone 1 count (0-0.4)",    "#",       0,1000, "neutral",        "Acc Z1"),
    ("pm_acc_zone_2",            "physical_advanced", "Acc zone 2 count (0.4-0.9)",  "#",       0, 500, "neutral",        "Acc Z2"),
    ("pm_acc_zone_3",            "physical_advanced", "Acc zone 3 count (0.9-1.5)",  "#",       0, 300, "neutral",        "Acc Z3"),
    ("pm_acc_zone_4",            "physical_advanced", "Acc zone 4 count (1.5-2.0)",  "#",       0, 200, "neutral",        "Acc Z4"),
    ("pm_acc_zone_5",            "physical_advanced", "Acc zone 5 count (2.0-3.0)",  "#",       0, 100, "neutral",        "Acc Z5"),
    ("pm_acc_zone_6",            "physical_advanced", "Acc zone 6 count (>3.0)",     "#",       0,  50, "up_is_better",   "Acc Z6"),
    ("pm_decl_zone_1",           "physical_advanced", "Decl zone 1 count (0-0.6)",   "#",       0,1000, "neutral",        "Decl Z1"),
    ("pm_decl_zone_2",           "physical_advanced", "Decl zone 2 count (0.6-1.1)", "#",       0, 500, "neutral",        "Decl Z2"),
    ("pm_decl_zone_3",           "physical_advanced", "Decl zone 3 count (1.1-1.6)", "#",       0, 300, "neutral",        "Decl Z3"),
    ("pm_decl_zone_4",           "physical_advanced", "Decl zone 4 count (1.6-2.2)", "#",       0, 200, "neutral",        "Decl Z4"),
    ("pm_decl_zone_5",           "physical_advanced", "Decl zone 5 count (2.2-3.0)", "#",       0, 100, "neutral",        "Decl Z5"),
    ("pm_decl_zone_6",           "physical_advanced", "Decl zone 6 count (>3.0)",    "#",       0,  50, "up_is_better",   "Decl Z6"),
    # ── BIOMECHANICS: overall (tutte le intensità) ────────────────────────
    ("pm_contact_dur_l_mean",    "biomechanics", "Contact duration sx media (sec)",  "sec",     0,    1, "neutral",        "Contact Dur L"),
    ("pm_contact_dur_r_mean",    "biomechanics", "Contact duration dx media (sec)",  "sec",     0,    1, "neutral",        "Contact Dur R"),
    ("pm_contact_dur_symmetry",  "biomechanics", "Contact duration symmetry (%)",    "%",     -30,   30, "neutral",        "Contact Symmetry"),
    ("pm_flight_dur_l_mean",     "biomechanics", "Flight duration sx media (sec)",   "sec",     0,    1, "neutral",        "Flight Dur L"),
    ("pm_flight_dur_r_mean",     "biomechanics", "Flight duration dx media (sec)",   "sec",     0,    1, "neutral",        "Flight Dur R"),
    ("pm_flight_dur_symmetry",   "biomechanics", "Flight duration symmetry (%)",     "%",     -30,   30, "neutral",        "Flight Symmetry"),
    ("pm_flight_ratio_l",        "biomechanics", "Flight ratio sx",                  "ratio",   0,    1, "neutral",        "Flight Ratio L"),
    ("pm_flight_ratio_r",        "biomechanics", "Flight ratio dx",                  "ratio",   0,    1, "neutral",        "Flight Ratio R"),
    ("pm_flight_ratio_symmetry", "biomechanics", "Flight ratio symmetry (%)",        "%",     -30,   30, "neutral",        "Flight Ratio Sym"),
    ("pm_stride_len_l_mean",     "biomechanics", "Lunghezza falcata sx media (cm)",  "cm",      0,  200, "neutral",        "Stride Length L"),
    ("pm_stride_len_r_mean",     "biomechanics", "Lunghezza falcata dx media (cm)",  "cm",      0,  200, "neutral",        "Stride Length R"),
    ("pm_stride_len_symmetry",   "biomechanics", "Lunghezza falcata symmetry (%)",   "%",     -30,   30, "neutral",        "Stride Sym"),
    ("pm_cadence",               "biomechanics", "Cadenza passi (steps/min)",        "spm",     0,  200, "neutral",        "Cadence"),
    ("pm_total_steps",           "biomechanics", "Passi totali",                     "#",       0,20000, "neutral",        "Total Steps"),
    # ── BIOMECHANICS: alta intensità (HID) ───────────────────────────────
    ("pm_hid_contact_symmetry",  "biomechanics", "HID contact symmetry (%)",         "%",     -30,   30, "neutral",        "HID Contact Sym"),
    ("pm_hid_flight_symmetry",   "biomechanics", "HID flight symmetry (%)",          "%",     -30,   30, "neutral",        "HID Flight Sym"),
    ("pm_hid_stride_l_mean",     "biomechanics", "HID stride length sx (cm)",        "cm",      0,  300, "neutral",        "HID Stride L"),
    ("pm_hid_stride_r_mean",     "biomechanics", "HID stride length dx (cm)",        "cm",      0,  300, "neutral",        "HID Stride R"),
    ("pm_hid_stride_symmetry",   "biomechanics", "HID stride symmetry (%)",          "%",     -30,   30, "neutral",        "HID Stride Sym"),
    ("pm_hid_steps",             "biomechanics", "Passi HID",                        "#",       0, 2000, "neutral",        "HID Steps"),
    # ── BIOMECHANICS: sprint ─────────────────────────────────────────────
    ("pm_sprint_contact_sym",    "biomechanics", "Sprint contact symmetry (%)",      "%",     -30,   30, "neutral",        "Sprint Contact Sym"),
    ("pm_sprint_flight_symmetry","biomechanics", "Sprint flight symmetry (%)",       "%",     -30,   30, "neutral",        "Sprint Flight Sym"),
    ("pm_sprint_stride_l_mean",  "biomechanics", "Sprint stride length sx (cm)",     "cm",      0,  400, "neutral",        "Sprint Stride L"),
    ("pm_sprint_stride_r_mean",  "biomechanics", "Sprint stride length dx (cm)",     "cm",      0,  400, "neutral",        "Sprint Stride R"),
    ("pm_sprint_stride_symmetry","biomechanics", "Sprint stride symmetry (%)",       "%",     -30,   30, "neutral",        "Sprint Stride Sym"),
    ("pm_sprint_steps",          "biomechanics", "Passi in sprint",                  "#",       0,  500, "neutral",        "Sprint Steps"),
]


def upgrade() -> None:
    rows = ", ".join(
        f"('{key}', '{area}', '{area}', '{desc}', '{unit}', {mn}, {mx}, '{direction}', '{display}', true)"
        for key, area, desc, unit, mn, mx, direction, display in _METRICS
    )
    op.execute(f"""
        INSERT INTO metric_catalog
            (metric_key, area, family, description, unit_default,
             min_value, max_value, direction, display_name, is_active)
        VALUES {rows}
        ON CONFLICT (metric_key) DO NOTHING
    """)


def downgrade() -> None:
    keys = ", ".join(f"'{key}'" for key, *_ in _METRICS)
    op.execute(f"DELETE FROM metric_catalog WHERE metric_key IN ({keys})")
