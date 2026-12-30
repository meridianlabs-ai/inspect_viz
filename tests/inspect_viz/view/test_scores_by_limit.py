import json
from typing import Literal

import pandas as pd
import pytest
from inspect_viz import Data
from inspect_viz.view import scores_by_limit, scores_by_limit_df


@pytest.mark.parametrize("max_tokens", [20480, 50000, 50003])
def test_last_limit_counts_most_expensive_sample(max_tokens: int) -> None:
    """Samples that all succeed give a success rate of 1 once nothing is over the limit."""
    tokens = [131, 1280, 5120, max_tokens]
    df = pd.DataFrame(
        {
            "model": "model1",
            "task_id": "task1",
            "sample_id": ["1", "2", "3", "4"],
            "score": "C",
            "model_usage": [
                json.dumps({"model1": {"total_tokens": count}}) for count in tokens
            ],
            "total_time": 1.0,
            "working_time": 1.0,
        }
    )

    result = scores_by_limit_df(df, score="score")

    assert len(result) == 100
    assert result["total_tokens"].iloc[[0, -1]].tolist() == [131, max_tokens]
    assert result["success_rate"].iloc[[0, -1]].tolist() == [0.25, 1.0]


@pytest.mark.parametrize(
    "usage", [{}, {"model1": {"total_tokens": 0}}], ids=["no usage", "0 tokens"]
)
@pytest.mark.parametrize(
    ("scale", "max_tokens", "first_limit", "x_scale"),
    [
        ("auto", 50000, 131, "log"),
        ("log", 50000, 131, "log"),
        ("linear", 50000, 0, "linear"),
        ("auto", 5120, 0, "linear"),
    ],
)
def test_sample_without_tokens(
    usage: dict[str, dict[str, int]],
    scale: Literal["log", "linear", "auto"],
    max_tokens: int,
    first_limit: int,
    x_scale: str,
) -> None:
    """A sample that used no tokens is under every limit, also on a log scale."""
    usages = [usage] + [
        {"model1": {"total_tokens": count}} for count in (131, 1280, max_tokens)
    ]
    df = pd.DataFrame(
        {
            "model": "model1",
            "task_id": "task1",
            "sample_id": ["1", "2", "3", "4"],
            "score": "C",
            "model_usage": [json.dumps(value) for value in usages],
            "total_time": 1.0,
            "working_time": 1.0,
        }
    )

    result = scores_by_limit_df(df, score="score", scale=scale)

    assert result["total_tokens"].iloc[[0, -1]].tolist() == [first_limit, max_tokens]
    first_rate = 0.25 if first_limit == 0 else 0.5
    assert result["success_rate"].iloc[[0, -1]].tolist() == [first_rate, 1.0]

    plot = scores_by_limit(Data.from_dataframe(result), scale=scale)
    assert f'"xScale": "{x_scale}"' in json.dumps(plot.config)
