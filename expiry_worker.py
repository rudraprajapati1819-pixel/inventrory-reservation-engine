import time
from inventory import release_expired_reservations

CHECK_INTERVAL = 5


def start_expiry_worker(stop_event):

    print("Inventory expiry worker started!")

    while not stop_event.is_set():

        try:
            released = release_expired_reservations()

            if released:
                print(
                    f"Expired reservations released: {released}"
                )

        except Exception as e:
            print("Expiry worker error:", e)

        stop_event.wait(CHECK_INTERVAL)

    print("Expiry worker stopped safely.")