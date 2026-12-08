# Azzurro autonomous hotel manager

## Run (Windows PowerShell, inside this folder)
    py --version
    py -m unittest discover -s tests -v
    $env:HOTEL_API_KEY = Read-Host "API key"
    py main.py            # dry run: reads only
    py main.py --live     # makes changes; asks you to type LIVE

For a practice day: start it on the web page, then run `--live` straight away.
Delete notice_override.json and api_log.jsonl before each new day.

## How it fits together
main -> manager.tick(): poll events -> read rooms/bookings -> reply -> notice moves
-> allocate -> clean -> repair.
- api_client: rate limit, backoff, dry run, log of every response (api_log.jsonl, key masked)
- rooms: allocation and comment rules    - messages: topics and replies
- notice: notice parser                  - manager: state, queues, deadlines

## Emergency notice
Rooms, floors, deadline (including "at HH:MM") and duration are read by pattern matching. Listed rooms are
not given out, guests are moved only if they would not leave in time, and those rooms
are cleaned first. The parser CANNOT understand every possible notice (for example staff
shortages). Read the printed PLAN. If it is wrong, create notice_override.json:

    {"rooms": ["304","402"], "deadline": "17:08", "until": "18:08",
     "empty": true, "clean": true, "repair": false}

It replaces the parsed plan while the program is running. Other kinds of notice need
a code change or a manual API call.

## Assumptions to check against api_log.jsonl
- Lists are under "rooms", "bookings", "events"; the cursor is "next".
- occupied_by holds a booking_id or guest name.
- booking.changed data holds the new fields (directly or under "changes").
- 409 messages say "until HH:MM"; /status marks the end with finished/status.

## Example output (illustrative, not from a real run)
    [06:00] DRY RUN: nothing will be changed
    [06:02] DRY RUN would POST /clean {'room': '201'}

## Changes after the 66/100 run
- A waiting guest may now use a room reserved for a later arrival.
- A guest who left no longer keeps a room reserved.
- A guest with a good pre-assigned room is no longer reported MISSED.
- A refused assignment now tries another room.
- Step-free and commented bookings are served first when due at the same time.
- More wording is recognised as a room problem.
- Restart: state is rebuilt by replaying events; nothing is saved to disk.
- Delete api_log.jsonl before a run, and keep it afterwards for review.
