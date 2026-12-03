"""The harness checks: links, stage status, and the stage 02/03 verdicts."""
import pytest

import check_harness as ch


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A tiny fake repo with the two stages the checks read."""
    for stage in ("02_research", "03_experiment"):
        (tmp_path / "stages" / stage / "output").mkdir(parents=True)
    (tmp_path / "experiments").mkdir()
    monkeypatch.setattr(ch, "ROOT", tmp_path)
    monkeypatch.setattr(ch, "STAGES", tmp_path / "stages")
    return tmp_path


def write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def test_broken_links_finds_missing_files_and_ignores_urls(tmp_path):
    write(tmp_path / "here.md", "x")
    md = write(tmp_path / "a.md", "[ok](here.md) [gone](missing.md) [web](https://x.org) [anchor](here.md#top)")
    assert ch.broken_links(md) == ["missing.md"]


def test_stage_status_reads_the_first_line(tmp_path):
    assert ch.stage_status(tmp_path).startswith("open")
    (tmp_path / "output").mkdir()
    write(tmp_path / "output" / "check.md", "fail: no data\nmore")
    assert ch.stage_status(tmp_path) == "fail: no data"


def a3(part4):
    return f"# A3\n## Part 3\nstuff\n## Part 4\n{part4}\n"


def test_stage_02_fails_without_the_data_check(repo):
    write(repo / "A3.md", a3("PLUTO `lotarea`"))
    assert ch.check_02().startswith("fail: stages/02_research/output/data-check.txt is missing")


def test_stage_02_fails_while_todo_data_is_left(repo):
    write(repo / "stages/02_research/output/data-check.txt", "PLUTO_COLUMNS: lotarea\n")
    write(repo / "A3.md", a3("PLUTO `lotarea` TODO(data)"))
    assert ch.check_02() == "fail: A3.md still has 1 TODO(data)"


def test_stage_02_fails_on_a_column_not_in_pluto(repo):
    write(repo / "stages/02_research/output/data-check.txt", "PLUTO_COLUMNS: lotarea, zipcode\n")
    write(repo / "A3.md", a3("PLUTO `lotarea`, PLUTO `postcode`"))
    assert ch.check_02() == "fail: Part 4 names PLUTO columns not in 24v2: ['postcode']"


def test_stage_02_passes_when_every_column_exists(repo):
    write(repo / "stages/02_research/output/data-check.txt", "PLUTO_COLUMNS: lotarea, zipcode\n")
    write(repo / "A3.md", a3("PLUTO `lotarea`, PLUTO `zipcode`"))
    assert ch.check_02().startswith("pass: 2 PLUTO columns")


RUNS_HEADER = "model,split,auc\n"


def test_stage_03_needs_a_benchmark(repo):
    write(repo / "experiments/runs.csv", RUNS_HEADER + "logreg,cv,0.6\nxgboost,cv,0.7\n")
    assert ch.check_03() == "fail: no benchmark row in runs.csv"


def test_stage_03_needs_two_models(repo):
    write(repo / "experiments/runs.csv", RUNS_HEADER + "benchmark,cv,0.55\nxgboost,cv,0.7\n")
    assert ch.check_03() == "fail: fewer than two models in runs.csv"


def test_stage_03_needs_exactly_one_holdout_score(repo):
    body = "benchmark,cv,0.55\nlogreg,cv,0.6\nxgboost,cv,0.7\n"
    write(repo / "experiments/runs.csv", RUNS_HEADER + body)
    assert ch.check_03() == "fail: holdout scored 0 times (must be exactly 1)"
    write(repo / "experiments/runs.csv", RUNS_HEADER + body + "xgboost,holdout,0.68\n")
    assert ch.check_03() == "pass"
    write(repo / "experiments/runs.csv", RUNS_HEADER + body + "xgboost,holdout,0.68\nlogreg,holdout,0.6\n")
    assert ch.check_03() == "fail: holdout scored 2 times (must be exactly 1)"
