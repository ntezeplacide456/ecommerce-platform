from config.celery import health_check_task


def test_health_check_task_is_serializable():
    health_check_task.push_request(delivery_info={"is_eager": True})
    try:
        assert health_check_task.run() == "ok"
    finally:
        health_check_task.pop_request()
