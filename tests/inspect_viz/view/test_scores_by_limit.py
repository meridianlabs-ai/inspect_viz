import json

import pandas as pd
import pytest
from inspect_viz.view import scores_by_limit_df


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
