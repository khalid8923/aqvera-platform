from ai.agents.programming.practice_engine import PracticeEngine
from ai.agents.programming.tests.test_practice_engine import FakeDB, FakeUser, _make_problem

engine = PracticeEngine(FakeDB(), FakeUser())
problem = _make_problem()

result = engine.start_attempt(problem)
attempt = result.attempt
print('Attempt ID:', attempt.attempt_id)
print('Attempt problem_id:', attempt.problem_id)
print('Attempt in registry:', attempt.attempt_id in engine._active_problems)

result = engine.submit_code(
    attempt_id=attempt.attempt_id,
    code="def hello():\n    return 'Hello, World!'",
    language="python",
)
print('Submit result:', result.success, result.error)
if result.feedback:
    print('Feedback text:', result.feedback.feedback_text[:100] if result.feedback.feedback_text else 'None')