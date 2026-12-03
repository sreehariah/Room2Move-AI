import math

import pytest

from room2move.detection.evaluate import evaluate_measurement


def test_measurement_metrics_perfect():
    m = evaluate_measurement([1.0, 2.0], [1.0, 2.0])
    assert m.mae_m3 == 0.0
    assert m.mape_pct == 0.0
    assert m.n == 2


def test_measurement_metrics_known_values():
    m = evaluate_measurement([1.2, 1.8], [1.0, 2.0])
    assert m.mae_m3 == pytest.approx(0.2)
    # (20% + 10%) / 2
    assert m.mape_pct == pytest.approx(15.0)


def test_measurement_handles_zero_ground_truth():
    m = evaluate_measurement([0.5, 1.0], [0.0, 1.0])
    # zero-truth sample excluded from MAPE but kept in MAE
    assert m.mae_m3 == pytest.approx(0.25)
    assert m.mape_pct == pytest.approx(0.0)


def test_measurement_length_mismatch():
    with pytest.raises(ValueError):
        evaluate_measurement([1.0], [1.0, 2.0])


def test_measurement_empty():
    with pytest.raises(ValueError):
        evaluate_measurement([], [])
