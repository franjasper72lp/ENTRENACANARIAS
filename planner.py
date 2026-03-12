from datetime import datetime, timedelta
import random


# =========================
# Determinar fase
# =========================

def determine_phase(weeks_to_race):

    if weeks_to_race > 12:
        return "BASE"
    elif 8 <= weeks_to_race <= 12:
        return "BUILD"
    elif 3 <= weeks_to_race < 8:
        return "PEAK"
    else:
        return "TAPER"


# =========================
# Catálogo sesiones
# =========================

def generate_session_catalog(phase):

    catalog = {

        "BASE": [
            ("Rodaje Z2", "10' calentamiento\n40' Z2 estable\n10' enfriamiento"),
            ("Fuerza general", "Circuito fuerza general\n3 vueltas"),
            ("Fartlek suave", "10' suave\n6x2' Z3\n10' enfriamiento")
        ],

        "BUILD": [
            ("Series umbral", "15' calentamiento\n4x8' Z3\n2' recuperación"),
            ("Intervalos VO2", "10' suave\n6x3' Z4\n2' recuperación")
        ],

        "PEAK": [
            ("Series cortas", "10' suave\n5x4' Z3\n1' recuperación"),
            ("Simulación carrera", "30' ritmo competición")
        ],

        "TAPER": [
            ("Activación", "10' suave\n3x2' Z3"),
            ("Rodaje ligero", "40' muy cómodo")
        ]
    }

    return random.choice(catalog[phase])


# =========================
# Generador bloque
# =========================

def generate_block(athlete, start_week, availability, race_date=None, current_ratio=None):

    sessions = []

    # -------------------------
    # Ajuste adaptativo ACWR
    # -------------------------

    adjustment_factor = 1.0

    if current_ratio:

        if current_ratio > 1.5:
            adjustment_factor = 0.8

        elif current_ratio < 0.7:
            adjustment_factor = 1.1

    # -------------------------
    # Fecha carrera
    # -------------------------

    race_date_obj = None

    if race_date:

        try:
            race_date_obj = datetime.strptime(str(race_date), "%Y-%m-%d")
        except:
            race_date_obj = None

    # -------------------------
    # Volumen base por modalidad
    # -------------------------

    if athlete.modality == "Ultra Trail":
        base_duration = 95
        long_run_multiplier = 1.8

    elif athlete.modality == "Trail":
        base_duration = 85
        long_run_multiplier = 1.6

    else:
        base_duration = 70
        long_run_multiplier = 1.5

    # -------------------------
    # Generar 4 semanas
    # -------------------------

    for i in range(4):

        week_number = start_week + i
        simulated_week_date = datetime.today() + timedelta(weeks=i)

        phase = "BASE"

        if race_date_obj:
            weeks_to_race = (race_date_obj - simulated_week_date).days // 7
            phase = determine_phase(weeks_to_race)

        # progresión mesociclo
        load_multiplier = [1.0, 1.1, 1.15, 0.85][i]

        # intensidad base
        if phase in ["BUILD", "PEAK"]:
            rpe_base = 6
        elif phase == "TAPER":
            rpe_base = 4
        else:
            rpe_base = 5

        # -------------------------
        # Distribución semanal
        # -------------------------

        training_days = availability
        rest_days = 7 - training_days

        week_sessions = []

        for day in range(7):

            # días de entrenamiento
            if day < training_days:

                session_type, description = generate_session_catalog(phase)

                if day == training_days - 1:
                    duration = int(base_duration * long_run_multiplier * load_multiplier)
                else:
                    duration = int(base_duration * load_multiplier)

                duration = int(duration * adjustment_factor)

                load = duration * rpe_base

                session = {
                    "week": week_number,
                    "type": session_type,
                    "description": description,
                    "duration": duration,
                    "rpe": rpe_base,
                    "load": load,
                    "phase": phase
                }

            # día descanso
            else:

                session = {
                    "week": week_number,
                    "type": "REST",
                    "description": "Descanso",
                    "duration": 0,
                    "rpe": 0,
                    "load": 0,
                    "phase": phase
                }

            week_sessions.append(session)

        sessions.extend(week_sessions)

    return sessions