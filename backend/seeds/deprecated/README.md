# Deprecated Seed Scripts

Questi script sono stati consolidati e non dovrebbero essere più utilizzati direttamente.

## ⚠️ NON UTILIZZARE QUESTI FILE

I dati seed sono ora gestiti tramite:
- **Development**: `backend/seeds/seed_all.py` (DEMO_10x10)
- **Production**: Setup minimale via migrazione iniziale

## File Deprecati

Questi file sono stati spostati qui per riferimento storico:
- `seed_data.py` - Legacy seed
- `seed_demo_players.py` - Seed players demo
- `seed_final.py` - Seed final
- `seed_player_progress_demo.py` - Seed progress demo
- `seed_simple_demo.py` - Seed semplice
- `seed_demo_data.py` - Seed demo EAV data
- `seed_giovani.py` - Seed team giovani
- `seed_ml_analytics.py` - Seed analytics
- `seed_new_model.py` - Seed model data
- `seed_player_stats.py` - Seed stats
- `seed_sync_operations.py` - Seed sync ops
- `seed_wellness_all_players.py` - Seed wellness
- `complete_seed_advanced.py` - Seed avanzato

## Migrazione

Se hai bisogno di funzionalità da questi file:
1. Estrai la logica necessaria
2. Aggiungi a `seed_all.py` sotto il profilo appropriato
3. Documenta in `SEEDING_GUIDE.md`

## Rimozione

Questi file verranno rimossi definitivamente nella release 2.0.0.
