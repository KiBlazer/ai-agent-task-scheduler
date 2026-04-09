import json
from pathlib import Path

from app.main import main, run


def test_run_reads_file_and_returns_schedule(tmp_path: Path) -> None:
    input_path = tmp_path / "input.json"
    input_path.write_text(
        json.dumps(
            {
                "tasks": [
                    {"id": "a", "type": "data_fetch", "estimated_seconds": 2, "dependencies": []},
                    {"id": "b", "type": "llm_call", "estimated_seconds": 3, "dependencies": ["a"]},
                ]
            }
        ),
        encoding="utf-8",
    )

    assert run(input_path) == {
        "execution_batches": [["a"], ["b"]],
        "critical_path_seconds": 5,
        "task_statuses": {"a": "completed", "b": "completed"},
    }


def test_main_prints_json_output(tmp_path: Path, capsys) -> None:
    input_path = tmp_path / "input.json"
    input_path.write_text(
        json.dumps(
            {
                "tasks": [
                    {"id": "a", "type": "data_fetch", "estimated_seconds": 2, "dependencies": []}
                ]
            }
        ),
        encoding="utf-8",
    )

    exit_code = main(["--input", str(input_path)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert '"critical_path_seconds": 2' in captured.out
    assert captured.err == ""


def test_main_reports_cycle_to_stderr(tmp_path: Path, capsys) -> None:
    input_path = tmp_path / "cycle.json"
    input_path.write_text(
        json.dumps(
            {
                "tasks": [
                    {"id": "a", "type": "llm_call", "estimated_seconds": 2, "dependencies": ["b"]},
                    {"id": "b", "type": "tool_call", "estimated_seconds": 3, "dependencies": ["a"]},
                ]
            }
        ),
        encoding="utf-8",
    )

    exit_code = main(["--input", str(input_path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.out == ""
    assert "dependency cycle detected" in captured.err


def test_main_reports_missing_file_to_stderr(capsys) -> None:
    exit_code = main(["--input", "missing.json"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.out == ""
    assert "No such file" in captured.err
