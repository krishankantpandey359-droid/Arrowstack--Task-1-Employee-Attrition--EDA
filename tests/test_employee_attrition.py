import numpy as np
import pandas as pd
import pytest

from src.employee_attrition import (
    attrition_rate_table,
    benjamini_hochberg,
    clean_employee_data,
    wilson_interval,
)


def test_clean_employee_data_preserves_raw_and_removes_constant_and_duplicates():
    raw = pd.DataFrame(
        {
            "EmployeeNumber": [1, 2, 2],
            "Department": ["Sales", "HR", "HR"],
            "Constant": ["same", "same", "same"],
            "Attrition": ["No", "Yes", "Yes"],
        }
    )
    original = raw.copy(deep=True)
    cleaned, constants, duplicates, log = clean_employee_data(raw)

    pd.testing.assert_frame_equal(raw, original)
    assert constants == ["Constant"]
    assert duplicates == 1
    assert cleaned.shape == (2, 3)
    assert cleaned["EmployeeNumber"].is_unique
    assert log["Rows"].tolist() == [3, 3, 2]


def test_clean_employee_data_handles_no_constant_or_duplicate_columns():
    raw = pd.DataFrame({"A": [1, 2], "B": ["x", "y"]})
    cleaned, constants, duplicates, _ = clean_employee_data(raw)
    assert constants == []
    assert duplicates == 0
    pd.testing.assert_frame_equal(cleaned, raw)


def test_attrition_rate_table_calculates_counts_rates_and_small_group_flag():
    frame = pd.DataFrame(
        {
            "Department": ["Sales", "Sales", "Sales", "HR", "HR"],
            "Attrition": ["Yes", "No", "Yes", "No", "No"],
        }
    )
    result = attrition_rate_table(frame, "Department", small_group_threshold=3)
    sales = result.loc["Sales"]
    hr = result.loc["HR"]
    assert sales["Employee_Count"] == 3
    assert sales["Attrition_Count"] == 2
    assert sales["Attrition_Rate_Percent"] == pytest.approx(66.67)
    assert not sales["Small_Group"]
    assert hr["Small_Group"]


def test_attrition_rate_table_rejects_missing_columns():
    with pytest.raises(ValueError, match="Required columns"):
        attrition_rate_table(pd.DataFrame({"Department": ["Sales"]}), "Department")


def test_wilson_interval_returns_valid_bounds():
    lower, upper = wilson_interval(5, 10)
    assert 0 < lower < 0.5 < upper < 1


def test_wilson_interval_handles_zero_denominator():
    lower, upper = wilson_interval(0, 0)
    assert np.isnan(lower)
    assert np.isnan(upper)


@pytest.mark.parametrize("successes,total", [(-1, 5), (6, 5), (1, -1)])
def test_wilson_interval_rejects_invalid_counts(successes, total):
    with pytest.raises(ValueError):
        wilson_interval(successes, total)


def test_benjamini_hochberg_adjusts_and_preserves_original_order():
    result = benjamini_hochberg([0.01, 0.04, 0.03])
    np.testing.assert_allclose(result, [0.03, 0.04, 0.04])


def test_benjamini_hochberg_handles_empty_values():
    assert benjamini_hochberg([]).size == 0


@pytest.mark.parametrize("values", [[-0.1, 0.2], [0.1, 1.1], [np.nan], [np.inf]])
def test_benjamini_hochberg_rejects_invalid_values(values):
    with pytest.raises(ValueError):
        benjamini_hochberg(values)


@pytest.mark.parametrize("value", ["yes", "Unknown", ""])
def test_attrition_rate_table_rejects_unexpected_attrition_labels(value):
    frame = pd.DataFrame({"Department": ["Sales", "HR"], "Attrition": ["Yes", "No"]})
    frame.loc[0, "Attrition"] = value
    with pytest.raises(ValueError, match="only 'Yes' or 'No'"):
        attrition_rate_table(frame, "Department")


def test_attrition_rate_table_rejects_missing_attrition_values():
    frame = pd.DataFrame({"Department": ["Sales", "HR"], "Attrition": ["Yes", None]})
    with pytest.raises(ValueError, match="Attrition contains missing"):
        attrition_rate_table(frame, "Department")


@pytest.mark.parametrize("threshold", [0, -1, 1.5, True])
def test_attrition_rate_table_requires_positive_integer_threshold(threshold):
    frame = pd.DataFrame({"Department": ["Sales"], "Attrition": ["Yes"]})
    with pytest.raises(ValueError, match="positive integer"):
        attrition_rate_table(frame, "Department", small_group_threshold=threshold)


@pytest.mark.parametrize("successes,total", [(1.5, 3), (1, 2.5), (1, 0)])
def test_wilson_interval_rejects_non_integer_or_inconsistent_counts(successes, total):
    with pytest.raises(ValueError):
        wilson_interval(successes, total)


def test_wilson_interval_rejects_non_finite_z():
    with pytest.raises(ValueError, match="finite and positive"):
        wilson_interval(1, 2, z=np.nan)
