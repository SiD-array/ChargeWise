"""Smoke tests for the evaluation harness."""

from chargewise.evaluate import evaluate_days, save_evaluation


def test_evaluate_days_smoke(tmp_path) -> None:
    result = evaluate_days(["asap", "cheapest", "edf", "oracle"], n_days=3)
    assert result["n_days"] == 3
    assert set(result["methods"]) == {"asap", "cheapest", "edf", "oracle"}
    assert len(result["days"]) == 3
    for method in result["methods"]:
        assert "objective" in result["summary"][method]
        assert len(result["schedules"][method]) == 3

    out = save_evaluation(result, results_dir=tmp_path)
    assert (out / "summary.json").is_file()
    assert (out / "per_day.json").is_file()
    assert (out / "schedules" / "asap.json").is_file()
