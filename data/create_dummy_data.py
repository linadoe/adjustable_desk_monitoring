import random
from datetime import datetime, timedelta
import json


def generate_desk_sensor_data(num_days=7, adjustments_per_day=8):
    """
    Generate dummy distance sensor data for a height-adjustable desk.

    Args:
        num_days: Number of days to simulate
        adjustments_per_day: Average number of desk adjustments per day

    Returns:
        List of event dictionaries with timestamp and distance measurements
    """
    events = []
    start_time = datetime.now() - timedelta(days=num_days)

    # Desk height positions (in cm from ground)
    SITTING_HEIGHT = random.uniform(65, 75)  # Typical sitting height
    STANDING_HEIGHT = random.uniform(105, 120)  # Typical standing height
    SENSOR_NOISE = 1.5  # cm of measurement noise

    current_height = SITTING_HEIGHT
    current_time = start_time

    for day in range(num_days):
        # Work hours: 8 AM to 6 PM
        work_start = current_time.replace(hour=8, minute=0, second=0)
        work_end = current_time.replace(hour=18, minute=0, second=0)

        # Generate random adjustment times during work hours
        num_adjustments = random.randint(
            max(1, adjustments_per_day - 3),
            adjustments_per_day + 3
        )

        for _ in range(num_adjustments):
            # Random time during work hours
            random_seconds = random.randint(0, int((work_end - work_start).total_seconds()))
            adjustment_time = work_start + timedelta(seconds=random_seconds)

            # Transition from current to target height
            target_height = STANDING_HEIGHT if current_height < 90 else SITTING_HEIGHT

            # Log start of movement
            events.append({
                "timestamp": adjustment_time.isoformat(),
                "event_type": "movement_started",
                "distance_cm": round(current_height + random.gauss(0, SENSOR_NOISE), 2),
                "status": "moving"
            })

            # Simulate movement (takes 3-8 seconds)
            movement_duration = random.uniform(3, 8)
            steps = int(movement_duration * 2)  # 2 measurements per second during movement

            for step in range(1, steps):
                progress = step / steps
                intermediate_height = current_height + (target_height - current_height) * progress
                step_time = adjustment_time + timedelta(seconds=step * 0.5)

                events.append({
                    "timestamp": step_time.isoformat(),
                    "event_type": "measurement",
                    "distance_cm": round(intermediate_height + random.gauss(0, SENSOR_NOISE), 2),
                    "status": "moving"
                })

            # Log end of movement
            final_time = adjustment_time + timedelta(seconds=movement_duration)
            events.append({
                "timestamp": final_time.isoformat(),
                "event_type": "movement_completed",
                "distance_cm": round(target_height + random.gauss(0, SENSOR_NOISE), 2),
                "status": "stable",
                "position": "standing" if target_height > 90 else "sitting"
            })

            current_height = target_height

        # Move to next day
        current_time += timedelta(days=1)

    return events


# Example usage
if __name__ == "__main__":
    # Generate 7 days of data with ~8 adjustments per day
    sensor_data = generate_desk_sensor_data(num_days=7, adjustments_per_day=8)

    # Print first 10 events
    print(f"Generated {len(sensor_data)} sensor events\n")
    print("First 10 events:")
    for event in sensor_data[:10]:
        print(json.dumps(event, indent=2))

    # Summary statistics
    movements = [e for e in sensor_data if e["event_type"] == "movement_completed"]
    sitting_to_standing = sum(1 for e in movements if e["position"] == "standing")
    standing_to_sitting = sum(1 for e in movements if e["position"] == "sitting")

    print(f"\n--- Summary ---")
    print(f"Total adjustments: {len(movements)}")
    print(f"Sit → Stand: {sitting_to_standing}")
    print(f"Stand → Sit: {standing_to_sitting}")