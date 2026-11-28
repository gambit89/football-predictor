
import unittest

from football_predictor.model import score_matrix
from football_predictor.dixon_coles import (
    dixon_coles_matrix,
    summarize_dixon_coles,
)


class DixonColesTests(unittest.TestCase):

    def test_zero_rho_matches_poisson(self):
        poisson = score_matrix(1.45, 1.10, 12)

        corrected = dixon_coles_matrix(
            1.45,
            1.10,
            rho=0,
            max_goals=12
        )

        for score, probability in poisson.items():
            self.assertAlmostEqual(
                corrected[score],
                probability,
                places=14
            )

    def test_only_four_low_scores_are_adjusted(self):
        poisson = score_matrix(1.45, 1.10, 12)

        corrected = dixon_coles_matrix(
            1.45,
            1.10,
            rho=-0.08,
            max_goals=12
        )

        # Tutti i risultati non corretti devono avere
        # lo stesso fattore di normalizzazione.
        reference_ratio = corrected["2-2"] / poisson["2-2"]

        unaffected_scores = [
            "0-2",
            "2-0",
            "2-2",
            "3-1",
        ]

        for score in unaffected_scores:
            self.assertAlmostEqual(
                corrected[score] / poisson[score],
                reference_ratio,
                places=12
            )

        # Il risultato 0-0 deve invece avere
        # un fattore differente.
        self.assertNotAlmostEqual(
            corrected["0-0"] / poisson["0-0"],
            reference_ratio,
            places=6
        )

    def test_matrix_sums_to_one(self):
        matrix = dixon_coles_matrix(
            1.70,
            0.95,
            rho=-0.08
        )

        self.assertAlmostEqual(
            sum(matrix.values()),
            1.0,
            places=12
        )

    def test_markets_sum_to_one(self):
        prediction = summarize_dixon_coles(
            1.70,
            0.95,
            rho=-0.08
        )

        # 1X2
        self.assertAlmostEqual(
            prediction["home_win"]
            + prediction["draw"]
            + prediction["away_win"],
            1.0,
            places=12
        )

        # Over / Under
        for key in ("15", "25", "35"):
            self.assertAlmostEqual(
                prediction[f"over_{key}"]
                + prediction[f"under_{key}"],
                1.0,
                places=12
            )

        # BTTS
        self.assertAlmostEqual(
            prediction["btts"] + prediction["no_btts"],
            1.0,
            places=12
        )

    def test_invalid_inputs_raise_value_error(self):
        invalid_inputs = [
            (0, 1.2, -0.08),
            (1.2, -1, -0.08),
            (1.2, 1.1, -0.20),
            (1.2, 1.1, 0.05),
            (float("nan"), 1.1, -0.08),
        ]

        for args in invalid_inputs:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    dixon_coles_matrix(*args)


if __name__ == "__main__":
    unittest.main()
