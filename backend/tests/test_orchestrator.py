from nff.orchestrator.celery_app import app, ping


def test_ping_task_runs_locally():
    # .apply() runs the task in this process, so no Redis is needed for the test.
    assert ping.apply(args=("hi",)).get() == {"pong": "hi"}


def test_ping_task_is_registered():
    assert "nff.orchestrator.celery_app.ping" in app.tasks
