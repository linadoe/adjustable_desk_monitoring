import random
from datetime import datetime, timedelta
import json


def generate_desk_sensor_data(num_days=7, adjustments_per_day=8, sample_interval_sec=5):
    """
    Generate realistic raw distance sensor data for a height-adjustable desk.

    Simulates output from a ToF (Time-of-Flight) distance sensor like VL53L0X.
    Data is intentionally raw - processing/cleaning happens in analysis.

    Args:
        num_days: Number of days to simulate
        adjustments_per_day: Average number of desk adjustments per day
        sample_interval_sec: Seconds between sensor readings (default 5)

    Returns:
        List of raw sensor readings with the following fields:
            ts: Unix timestamp in milliseconds
            id: Sensor identifier string
            seq: Sequence number for packet ordering / gap detection
            d: Distance measurement in mm (-1 indicates error)
            stat: Status code (0=valid, 1=sigma_fail, 2=signal_fail, 3=out_of_bounds, 4=error)
            sig: Signal strength (higher = more reliable)
            amb: Ambient light level (can affect ToF accuracy)
    """
    readings = []
    start_time = datetime.now() - timedelta(days=num_days)
    start_time = start_time.replace(hour=8, minute=0, second=0, microsecond=0)

    SENSOR_ID = "DSK_ToF_001"

    # Desk height positions in mm (raw sensor units)
    SITTING_HEIGHT = random.randint(700, 750)
    STANDING_HEIGHT = random.randint(1100, 1180)

    # Noise/error parameters
    BASE_NOISE_MM = 3  # Typical ToF sensor noise
    OUTLIER_PROBABILITY = 0.002
    ERROR_PROBABILITY = 0.001  # Occasional failed readings

    current_height = SITTING_HEIGHT
    seq = 0

    for day in range(num_days):
        day_start = start_time + timedelta(days=day)
        work_start = day_start.replace(hour=8, minute=0)
        work_end = day_start.replace(hour=18, minute=0)

        # Plan adjustment times for this day
        num_adjustments = random.randint(
            max(1, adjustments_per_day - 3),
            adjustments_per_day + 3
        )

        adjustment_times = sorted([
            work_start + timedelta(seconds=random.randint(0, int((work_end - work_start).total_seconds())))
            for _ in range(num_adjustments)
        ])

        adjustment_idx = 0
        in_transition = False
        transition_start_height = current_height
        transition_target_height = current_height
        transition_start_time = None
        transition_duration = 0

        current_time = work_start
        while current_time <= work_end:
            # Check if we should start a new transition
            if adjustment_idx < len(adjustment_times) and current_time >= adjustment_times[adjustment_idx]:
                in_transition = True
                transition_start_time = current_time
                transition_start_height = current_height
                transition_target_height = STANDING_HEIGHT if current_height < 900 else SITTING_HEIGHT
                transition_duration = random.uniform(4, 8)
                adjustment_idx += 1

            # Calculate current height
            if in_transition:
                elapsed = (current_time - transition_start_time).total_seconds()
                if elapsed >= transition_duration:
                    current_height = transition_target_height
                    in_transition = False
                else:
                    progress = elapsed / transition_duration
                    eased_progress = progress * progress * (3 - 2 * progress)
                    current_height = transition_start_height + (transition_target_height - transition_start_height) * eased_progress

            # Simulate sensor reading
            ts_ms = int(current_time.timestamp() * 1000)

            # Check for error condition
            if random.random() < ERROR_PROBABILITY:
                # Failed reading - sensor returns error
                readings.append({
                    "ts": ts_ms,
                    "id": SENSOR_ID,
                    "seq": seq,
                    "d": -1,  # Error value
                    "stat": 4,  # Status: error/timeout
                    "sig": 0,
                    "amb": random.randint(0, 50)
                })
            else:
                # Normal reading
                noise = random.gauss(0, BASE_NOISE_MM)

                # Occasional outlier
                if random.random() < OUTLIER_PROBABILITY:
                    noise += random.choice([-1, 1]) * random.randint(50, 150)

                raw_distance = int(current_height + noise)

                # Signal strength varies with distance and conditions
                base_signal = max(10, 200 - int(current_height / 10))
                signal_strength = base_signal + random.randint(-20, 20)

                # Ambient light level (higher during day)
                hour = current_time.hour
                ambient = random.randint(5, 30) if 10 <= hour <= 16 else random.randint(0, 15)

                # Status: 0=valid, 1=sigma_fail, 2=signal_fail, 3=out_of_bounds, 4=error
                status = 0
                if signal_strength < 30:
                    status = 2  # Weak signal
                elif raw_distance > 2000 or raw_distance < 50:
                    status = 3  # Out of range

                readings.append({
                    "ts": ts_ms,
                    "id": SENSOR_ID,
                    "seq": seq,
                    "d": raw_distance,
                    "stat": status,
                    "sig": signal_strength,
                    "amb": ambient
                })

            seq += 1
            current_time += timedelta(seconds=sample_interval_sec)

    return readings


def transform_to_event_log(raw_readings, field_map=None):
    """
    Transform raw sensor data into human-readable event logs for analysis.

    Args:
        raw_readings: List of raw sensor readings
        field_map: Dictionary mapping logical names to raw field names and settings.
            Expected keys:
                timestamp: Raw field name for timestamp (default: "ts")
                timestamp_unit: "ms" or "s" for milliseconds/seconds (default: "ms")
                distance: Raw field name for distance (default: "d")
                distance_unit: "mm" or "cm" (default: "mm")
                sensor_id: Raw field name for sensor ID (default: "id")
                sequence: Raw field name for sequence number (default: "seq")
                status: Raw field name for status code (default: "stat")

    Returns:
        List of event logs with the following fields:
            sensor_id: Sensor identifier
            timestamp: Human-readable datetime string (YYYY-MM-DD HH:MM:SS)
            date: Date portion (YYYY-MM-DD)
            time: Time portion (HH:MM:SS)
            distance_cm: Distance in centimeters (None if error)
            seq: Sequence number for ordering
            status: Human-readable status string
            is_valid: Boolean indicating if reading is valid
    """
    # Default field mapping
    default_map = {
        "timestamp": "ts",
        "timestamp_unit": "ms",
        "distance": "d",
        "distance_unit": "mm",
        "sensor_id": "id",
        "sequence": "seq",
        "status": "stat"
    }

    # Merge with provided map
    mapping = {**default_map, **(field_map or {})}

    status_map = {
        0: "valid",
        1: "sigma_fail",
        2: "signal_fail",
        3: "out_of_bounds",
        4: "error"
    }

    event_log = []

    for reading in raw_readings:
        # Convert timestamp
        ts_value = reading[mapping["timestamp"]]
        if mapping["timestamp_unit"] == "ms":
            ts_value = ts_value / 1000
        dt = datetime.fromtimestamp(ts_value)

        # Convert distance to cm, handle errors
        raw_distance = reading[mapping["distance"]]
        distance_cm = None
        if raw_distance > 0:
            if mapping["distance_unit"] == "mm":
                distance_cm = round(raw_distance / 10, 1)
            else:
                distance_cm = round(raw_distance, 1)

        # Get status
        status_code = reading.get(mapping["status"], 0)

        event = {
            "sensor_id": reading[mapping["sensor_id"]],
            "timestamp": dt.strftime("%Y-%m-%d %H:%M:%S"),
            "date": dt.strftime("%Y-%m-%d"),
            "time": dt.strftime("%H:%M:%S"),
            "distance_cm": distance_cm,
            "seq": reading[mapping["sequence"]],
            "status": status_map.get(status_code, "unknown"),
            "is_valid": status_code == 0
        }

        event_log.append(event)

    return event_log




# Example usage
if __name__ == "__main__":
    # Generate 7 days of data with ~8 adjustments per day
    raw_data = generate_desk_sensor_data(num_days=7, adjustments_per_day=8)

    # Transform to event log
    event_log = transform_to_event_log(raw_data)

    # Print sample of raw data
    print("=== Raw Sensor Data (first 3) ===")
    for reading in raw_data[:3]:
        print(json.dumps(reading, indent=2))

    # Save all files
    with open("dummy_sensor_data_raw.json", "w") as f:
        json.dump(raw_data, f, indent=2)
    print("\nRaw data saved to dummy_sensor_data_raw.json")

    with open("dummy_sensor_data_events.json", "w") as f:
        json.dump(event_log, f, indent=2)
    print("Event log saved to dummy_sensor_data_events.json")

