"""Reusable employee-attrition EDA and statistical helpers."""

import numpy as np
import pandas as pd


def clean_employee_data(frame):
    """Return an analytical copy without constant columns or exact duplicates."""
    if not isinstance(frame, pd.DataFrame):
        raise TypeError("frame must be a pandas DataFrame")

    original_shape = frame.shape
    data = frame.copy()

    constant_columns = [
        column
        for column in data.columns
        if data[column].nunique(dropna=False) <= 1
    ]
    data = data.drop(columns=constant_columns)
    after_constant_shape = data.shape

    duplicate_rows_removed = int(data.duplicated().sum())
    data = data.drop_duplicates().reset_index(drop=True)
    after_duplicate_shape = data.shape

    cleaning_log = pd.DataFrame(
        [
            [
                "Original dataset",
                original_shape[0],
                original_shape[1],
                "Source dataframe kept unchanged",
            ],
            [
                "After removing constant columns",
                after_constant_shape[0],
                after_constant_shape[1],
                f"Removed: {constant_columns}" if constant_columns else "No constant columns found",
            ],
            [
                "After removing exact duplicate rows",
                after_duplicate_shape[0],
                after_duplicate_shape[1],
                f"Removed {duplicate_rows_removed} duplicate rows",
            ],
        ],
        columns=["Step", "Rows", "Columns", "Decision"],
    )
    return data, constant_columns, duplicate_rows_removed, cleaning_log


def attrition_rate_table(frame, group_col, small_group_threshold=30):
    """Calculate employee counts and observed attrition rates by group."""
    required = {group_col, "Attrition"}
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"Required columns are missing: {missing}")
    if (
        isinstance(small_group_threshold, bool)
        or not isinstance(small_group_threshold, (int, np.integer))
        or small_group_threshold < 1
    ):
        raise ValueError("small_group_threshold must be a positive integer")
    if frame[group_col].isna().any():
        raise ValueError(f"{group_col} contains missing group labels")
    if frame["Attrition"].isna().any():
        raise ValueError("Attrition contains missing values")
    unexpected = sorted(set(frame["Attrition"].unique()) - {"Yes", "No"})
    if unexpected:
        raise ValueError(f"Attrition must contain only 'Yes' or 'No'; found: {unexpected}")

    grouped = frame.groupby(group_col, dropna=False, observed=True)
    result = grouped["Attrition"].agg(
        Employee_Count="size",
        Attrition_Count=lambda values: int((values == "Yes").sum()),
    )
    result["Attrition_Rate_Percent"] = (
        result["Attrition_Count"] / result["Employee_Count"] * 100
    ).round(2)
    result["Small_Group"] = (
        result["Employee_Count"] < small_group_threshold
    )
    return result.sort_values(
        "Attrition_Rate_Percent",
        ascending=False,
    )


def wilson_interval(successes, total, z=1.96):
    """Return the Wilson score interval for a binomial proportion."""
    if (
        isinstance(total, bool) or not isinstance(total, (int, np.integer))
        or isinstance(successes, bool) or not isinstance(successes, (int, np.integer))
    ):
        raise ValueError("successes and total must be integers")
    if total == 0:
        if successes == 0:
            return (np.nan, np.nan)
        raise ValueError("Require 0 <= successes <= total and total > 0")
    if total < 0 or successes < 0 or successes > total:
        raise ValueError("Require 0 <= successes <= total and total > 0")
    if not np.isfinite(z) or z <= 0:
        raise ValueError("z must be finite and positive")

    proportion = successes / total
    denominator = 1 + (z**2 / total)
    center = (
        proportion + (z**2 / (2 * total))
    ) / denominator
    margin = (z / denominator) * np.sqrt(
        (proportion * (1 - proportion) / total)
        + (z**2 / (4 * total**2))
    )
    return (
        max(0.0, center - margin),
        min(1.0, center + margin),
    )


def benjamini_hochberg(p_values):
    """Adjust p-values with the Benjamini-Hochberg false-discovery procedure."""
    values = np.asarray(p_values, dtype=float)
    if values.ndim != 1:
        raise ValueError("p_values must be one-dimensional")
    if not np.isfinite(values).all():
        raise ValueError("p_values must contain finite values")
    if ((values < 0) | (values > 1)).any():
        raise ValueError("p_values must be between 0 and 1")
    if values.size == 0:
        return np.array([], dtype=float)

    order = np.argsort(values)
    ranked = np.arange(1, len(values) + 1)
    adjusted_sorted = values[order] * len(values) / ranked
    adjusted_sorted = np.minimum.accumulate(adjusted_sorted[::-1])[::-1]
    adjusted = np.empty(len(values), dtype=float)
    adjusted[order] = np.minimum(adjusted_sorted, 1.0)
    return adjusted
