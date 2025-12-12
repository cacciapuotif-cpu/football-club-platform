"""
WhatsApp Message Templates in Italian

These templates are used for various bot interactions.
Note: Pre-approved templates are required for initial contact.
"""

# Wellness check-in messages
WELLNESS_TEMPLATES = {
    "morning_checkin": """Buongiorno {name}! 👋

Come ti senti oggi?
Rispondi con un numero da 1 a 10:
• 1 = malissimo
• 10 = perfettamente in forma

Esempio: 8""",

    "ask_sleep": """Perfetto! 😊

Quante ore hai dormito stanotte?
Rispondi con un numero (anche con decimali).

Esempi: 7 oppure 7.5""",

    "ask_soreness": """Ottimo! 💤

Hai dolori muscolari oggi?
Rispondi da 1 a 10:
• 1 = nessun dolore
• 10 = dolori molto forti

Esempio: 3""",

    "confirmation": """✅ Dati registrati!

📊 Riepilogo di oggi ({date}):
• Benessere generale: {wellness}/10 {wellness_emoji}
• Ore di sonno: {sleep}h {sleep_emoji}
• Dolori muscolari: {soreness}/10 {soreness_emoji}

{recommendation}

Buon allenamento! 💪⚽""",

    "invalid_number": """⚠️ Risposta non valida.

Per favore rispondi con un numero.
Esempio: 7 oppure 8""",

    "number_out_of_range": """⚠️ Numero non valido.

Il valore deve essere tra {min_val} e {max_val}.
Riprova per favore.""",

    "timeout": """⏰ Sessione scaduta.

Non ho ricevuto la tua risposta in tempo.
Per ricominciare, rispondi con 'start' o aspetta il prossimo promemoria mattutino.""",

    "help": """ℹ️ Comandi disponibili:

• *start* - Inizia check-in wellness
• *stato* - Visualizza il tuo stato attuale
• *help* - Mostra questo messaggio

Per domande o problemi, contatta il tuo preparatore.""",

    "unknown_command": """❓ Comando non riconosciuto.

Scrivi *help* per vedere i comandi disponibili.""",
}

# Alert messages for staff
ALERT_TEMPLATES = {
    "high_risk_player": """⚠️ ALERT - Rischio Elevato

👤 Giocatore: {player_name}
📅 Data: {date}

🔴 Indicatori critici:
{indicators}

💡 Raccomandazione:
{recommendation}

Consulta il report completo: {report_link}""",

    "acwr_danger": """🔴 ALERT ACWR - Rischio Infortunio

👤 {player_name}
📊 ACWR: {acwr} ({status})

Il carico di allenamento è {direction}.

⚠️ Azione richiesta:
{recommendation}

Report: {report_link}""",

    "wellness_declining": """📉 ALERT - Wellness in Calo

👤 {player_name}
📆 Trend ultimi 7 giorni: ⬇️ -{decline}%

Metriche in peggioramento:
{metrics}

💡 Suggerimento: Valuta giorno di recupero o riduzione carico.

Dettagli: {report_link}""",

    "recovery_incomplete": """😴 ALERT - Recupero Insufficiente

👤 {player_name}
⏰ Ore sonno media 3gg: {sleep_avg}h (< 7h)

Il giocatore potrebbe non essere completamente recuperato.

⚠️ Monitora durante l'allenamento.

Report: {report_link}""",
}

# Weekly team report
TEAM_REPORT_TEMPLATE = """📊 REPORT SETTIMANALE - {team_name}

📅 Settimana: {week_start} - {week_end}

👥 STATO SQUADRA:
🟢 Ottimali: {optimal_count} giocatori
🟡 Attenzione: {caution_count} giocatori
🔴 Rischio: {danger_count} giocatori

📈 TOP PERFORMERS:
{top_performers}

⚠️ DA MONITORARE:
{players_to_watch}

💪 CARICO MEDIO:
• ACWR medio: {avg_acwr}
• Strain: {avg_strain}
• Monotony: {avg_monotony}

📋 Report completo: {report_link}

---
🤖 Report automatico Football Club Platform"""


def get_wellness_emoji(score: int) -> str:
    """Get emoji for wellness score."""
    if score <= 3:
        return "😫"
    elif score <= 5:
        return "😐"
    elif score <= 7:
        return "🙂"
    elif score <= 9:
        return "😊"
    else:
        return "🤩"


def get_sleep_emoji(hours: float) -> str:
    """Get emoji for sleep hours."""
    if hours < 6:
        return "😴💤"
    elif hours < 7:
        return "😪"
    elif hours <= 9:
        return "✅"
    else:
        return "💤💤"


def get_soreness_emoji(score: int) -> str:
    """Get emoji for muscle soreness."""
    if score <= 2:
        return "✅"
    elif score <= 5:
        return "😐"
    elif score <= 7:
        return "😣"
    else:
        return "🤕"


def format_wellness_confirmation(
    wellness: int,
    sleep: float,
    soreness: int,
    date: str,
    recommendation: str = ""
) -> str:
    """
    Format confirmation message with emojis.

    Args:
        wellness: Wellness score (1-10)
        sleep: Sleep hours
        soreness: Muscle soreness (1-10)
        date: Date string
        recommendation: Optional recommendation text

    Returns:
        Formatted confirmation message
    """
    return WELLNESS_TEMPLATES["confirmation"].format(
        date=date,
        wellness=wellness,
        wellness_emoji=get_wellness_emoji(wellness),
        sleep=sleep,
        sleep_emoji=get_sleep_emoji(sleep),
        soreness=soreness,
        soreness_emoji=get_soreness_emoji(soreness),
        recommendation=recommendation or "Continua così! 💪"
    )


def format_acwr_alert(
    player_name: str,
    acwr: float,
    classification: str,
    recommendation: str,
    report_link: str
) -> str:
    """Format ACWR alert message."""
    direction_map = {
        "danger": "troppo alto" if acwr > 1.5 else "troppo basso",
        "caution": "elevato" if acwr > 1.3 else "sotto-ottimale",
        "optimal": "ottimale"
    }

    status_map = {
        "danger": "🔴 PERICOLO",
        "caution": "🟡 ATTENZIONE",
        "optimal": "🟢 OTTIMALE"
    }

    return ALERT_TEMPLATES["acwr_danger"].format(
        player_name=player_name,
        acwr=f"{acwr:.2f}",
        status=status_map.get(classification, "N/D"),
        direction=direction_map.get(classification, "anomalo"),
        recommendation=recommendation,
        report_link=report_link
    )
