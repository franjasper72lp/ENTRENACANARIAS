from collections import defaultdict


def calculate_acwr(loads):

    if len(loads) < 4:
        return None, "Sin datos"

    alpha_acute = 0.5
    alpha_chronic = 0.1

    acute = loads[-1]
    chronic = loads[-1]

    for load in reversed(loads[:-1]):
        acute = alpha_acute * load + (1 - alpha_acute) * acute
        chronic = alpha_chronic * load + (1 - alpha_chronic) * chronic

    ratio = round(acute / chronic, 2) if chronic > 0 else None

    if ratio is None:
        status = "Sin datos"
    elif 0.8 <= ratio <= 1.3:
        status = "Óptimo"
    elif 0.6 <= ratio < 0.8 or 1.3 < ratio <= 1.5:
        status = "Precaución"
    else:
        status = "Riesgo"

    return ratio, status

def calculate_performance_chart(loads):

    fitness_values = []
    fatigue_values = []
    form_values = []

    fitness = 0
    fatigue = 0

    fitness_alpha = 1/42
    fatigue_alpha = 1/7

    for load in loads:

        fitness = fitness + fitness_alpha * (load - fitness)
        fatigue = fatigue + fatigue_alpha * (load - fatigue)

        form = fitness - fatigue

        fitness_values.append(round(fitness,2))
        fatigue_values.append(round(fatigue,2))
        form_values.append(round(form,2))

    return fitness_values, fatigue_values, form_values


def group_sessions_by_week(sessions):
    """
    Agrupa sesiones por semana y calcula carga semanal
    """

    sessions_by_week = defaultdict(list)
    weekly_load = defaultdict(int)

    for s in sessions:
        sessions_by_week[s.week].append(s)
        weekly_load[s.week] += s.load or 0

    sorted_weeks = sorted(weekly_load.keys())
    loads = [weekly_load[w] for w in sorted_weeks]

    return dict(sessions_by_week), dict(weekly_load), loads