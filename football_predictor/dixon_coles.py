
"""Dixon-Coles low-score correction built on the existing Poisson lambdas."""

from math import isfinite

from .model import score_matrix


def dixon_coles_matrix(lambda_home, lambda_away, rho=-0.08, max_goals=12):
    """
    Calcola la matrice dei risultati con correzione Dixon-Coles.

    Le lambda sono quelle già calcolate dal modello Poisson.
    rho è provvisorio e dovrà essere calibrato sui dati storici.
    """
    values = (lambda_home, lambda_away, rho)

    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(value)
        for value in values
    ):
        raise ValueError("Lambda e rho devono essere numeri finiti.")

    if lambda_home <= 0 or lambda_away <= 0:
        raise ValueError("Le lambda devono essere maggiori di zero.")

    # Intervallo prudenziale per il range lambda 0.15–4.5 dell'app.
    if not -0.15 <= rho <= 0.04:
        raise ValueError("rho deve essere compreso tra -0.15 e 0.04.")

    if not isinstance(max_goals, int) or isinstance(max_goals, bool) or max_goals < 1:
        raise ValueError("max_goals deve essere un intero positivo.")

    # Matrice Poisson di partenza.
    matrix = score_matrix(
        float(lambda_home),
        float(lambda_away),
        max_goals
    )

    # Correzione dei quattro risultati a basso punteggio.
    correction_factors = {
        "0-0": 1 - lambda_home * lambda_away * rho,
        "0-1": 1 + lambda_home * rho,
        "1-0": 1 + lambda_away * rho,
        "1-1": 1 - rho,
    }

    corrected = {
        score: probability * correction_factors.get(score, 1.0)
        for score, probability in matrix.items()
    }

    if any(
        probability <= 0 or not isfinite(probability)
        for probability in corrected.values()
    ):
        raise ValueError("La correzione ha prodotto probabilità non valide.")

    # Normalizzazione della matrice corretta.
    total = sum(corrected.values())

    return {
        score: probability / total
        for score, probability in corrected.items()
    }


def summarize_dixon_coles(
    lambda_home,
    lambda_away,
    rho=-0.08,
    max_goals=12
):
    """Ricava i mercati di scommessa dalla matrice Dixon-Coles."""

    matrix = dixon_coles_matrix(
        lambda_home,
        lambda_away,
        rho,
        max_goals
    )

    outcomes = {
        score: tuple(map(int, score.split("-")))
        for score in matrix
    }

    # 1X2
    home_win = sum(
        p for score, p in matrix.items()
        if outcomes[score][0] > outcomes[score][1]
    )

    draw = sum(
        p for score, p in matrix.items()
        if outcomes[score][0] == outcomes[score][1]
    )

    away_win = sum(
        p for score, p in matrix.items()
        if outcomes[score][0] < outcomes[score][1]
    )

    # Over / Under
    markets = {}

    for threshold in (1.5, 2.5, 3.5):
        over = sum(
            p for score, p in matrix.items()
            if sum(outcomes[score]) > threshold
        )

        key = str(threshold).replace(".", "")

        markets[f"over_{key}"] = over
        markets[f"under_{key}"] = 1 - over

    # BTTS
    btts = sum(
        p for score, p in matrix.items()
        if outcomes[score][0] > 0
        and outcomes[score][1] > 0
    )

    return {
        "lambda_home": lambda_home,
        "lambda_away": lambda_away,
        "rho": rho,

        "home_win": home_win,
        "draw": draw,
        "away_win": away_win,

        **markets,

        "btts": btts,
        "no_btts": 1 - btts,

        "most_likely_score": max(
            matrix.items(),
            key=lambda item: item[1]
        )[0],

        "top_scores": sorted(
            matrix.items(),
            key=lambda item: item[1],
            reverse=True
        )[:10],
    }
