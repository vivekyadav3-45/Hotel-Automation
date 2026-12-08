import argparse, getpass, os, time
from api_client import Api
from manager import HotelManager
from config import POLL_SECONDS

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="send real changes (default: dry run)")
    live = parser.parse_args().live
    key = os.getenv("HOTEL_API_KEY") or getpass.getpass("API key (hidden): ")
    if live and input("This will change the hotel. Type LIVE to continue: ") != "LIVE":
        return
    hotel = HotelManager(Api(key.strip(), live))
    hotel.log("LIVE mode" if live else "DRY RUN: nothing will be changed")
    ticks = 0
    try:
        while True:
            status = hotel._get("/status")
            if status and (status.get("finished") or status.get("day_finished")
                           or str(status.get("status")).lower() in ("finished", "complete", "completed")
                           or hotel.now >= 22 * 60):
                break
            if status:
                try:
                    hotel.tick()
                except Exception as e:
                    hotel.log(f"ERROR (continuing): {e!r}")
            else:
                hotel.log("No status from API; retrying")
            ticks += 1
            if ticks % 20 == 0:
                hotel.summary()
            time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        hotel.log("Stopped by user")
    hotel.summary()

if __name__ == "__main__":
    main()
