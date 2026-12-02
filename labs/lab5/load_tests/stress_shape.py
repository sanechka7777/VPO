"""ЛР5: ramp 20→40→60→80 пользователей, затем восстановление до 1."""
from locust import LoadTestShape


class ProgressiveStress(LoadTestShape):
    stages = [
        (60, 20, 5),
        (120, 40, 5),
        (180, 60, 5),
        (240, 80, 5),
        (300, 1, 10),
        (360, 1, 1),
    ]

    def tick(self):
        elapsed = self.get_run_time()
        for seconds, users, spawn_rate in self.stages:
            if elapsed < seconds:
                return users, spawn_rate
        return None
