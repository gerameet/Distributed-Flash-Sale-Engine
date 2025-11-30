from locust import HttpUser, task, between
import random

class FlashSaleUser(HttpUser):
    wait_time = between(0.5, 2) # Users act quickly

    @task
    def attempt_purchase(self):
        # EVERYONE fights for the same seat to force race conditions
        seat_id = 5 
        user_id = 99

        # 1. Try to Reserve (Redis)
        with self.client.post(
            "/api/v1/reserve", 
            json={"user_id": user_id, "seat_id": seat_id}, 
            catch_response=True
        ) as response:
            
            # If 409, it means the seat is taken. This is a SUCCESSFUL test of our logic.
            if response.status_code == 409:
                response.success()
                return
            
            if response.status_code != 200:
                response.failure(f"Reserve failed: {response.status_code}")
                return

        # 2. Try to Buy (Postgres) - Only if Reserve succeeded
        with self.client.post(
            "/api/v1/buy", 
            json={"user_id": user_id, "seat_id": seat_id},
            catch_response=True
        ) as buy_response:
            
            if buy_response.status_code == 200:
                print(f"🎉 WINNER: User {user_id} secured seat {seat_id}!")
            elif buy_response.status_code == 409:
                # Optimistic lock caught a race condition
                buy_response.success()
            else:
                buy_response.failure(f"Buy failed: {buy_response.status_code}")