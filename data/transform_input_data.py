'''
How the data will probably look like:
{
  "timestamp": "2025-11-20T15:36:48.116544",
  "distance_cm": 111.94,
}

How the data should look like:
{
  "timestamp": "2025-11-20T15:36:48.116544",
  "event_type": "measurement",
  "distance_cm": 111.94,
  "status": "moving"
}
{
  "timestamp": "2025-11-20T15:36:48.791384",
  "distance_cm": 120.11,
  "status": "stable",
  "position": "standing"
}
we need to add status, and position (if applicable)
status: "moving" or "stable"
position: "sitting" or "standing" (only for stable measurements)
'''

def transform_raw_data_to_event_logs(raw_data):
    # todo see how "timestamp" and "distance_cm" are stored in raw_data and transform accordingly


    # todo add logic to determine "status" and "position"
    event_logs = []
    for entry in raw_data:
        event_log = {
            "timestamp": entry["timestamp"],
            "distance_cm": entry["distance_cm"],
        }

        event_logs.append(event_log)

    return event_logs


