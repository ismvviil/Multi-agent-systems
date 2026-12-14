import json

from portfolio_agents.agents.supervisor import make_route
from portfolio_agents.study.tools import read_student


def test_read_student_finds_weak_subjects_weakest_first():
    profile = json.loads(read_student.invoke({"path": "data/sample_student.json"}))
    assert profile["weak_subjects"] == ["Linear Algebra", "Probability and Statistics"]
    assert profile["average"] == 12.3


def test_read_student_missing_file():
    assert read_student.invoke({"path": "nope.json"}).startswith("ERROR")


def test_study_route_accepts_only_study_workers():
    route = make_route(("student_reader",))
    assert route(next="student_reader", reason="x").next == "student_reader"
    schema = route.model_json_schema()["properties"]["next"]
    assert schema["enum"] == ["student_reader", "FINISH"]
