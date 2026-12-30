from locust import HttpUser, between, task


class EcommercePhase0User(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(3)
    def live(self):
        self.client.get("/health/live/")

    @task(2)
    def api_health(self):
        self.client.get("/api/v1/health/")
