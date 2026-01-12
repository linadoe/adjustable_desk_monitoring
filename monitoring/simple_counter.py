import json
from datetime import datetime, date
import matplotlib.pyplot as plt


def classify_events(event_log, down_range_cm=(65, 80), up_range_cm=(105, 125), movement_threshold_cm=2.0):
    """
    Classify each event based on height ranges and movement.

    Args:
        event_log: List of event logs from transform_to_event_log()
        down_range_cm: Tuple (min, max) for sitting/down position (default: 65-80 cm)
        up_range_cm: Tuple (min, max) for standing/up position (default: 105-125 cm)
        movement_threshold_cm: Minimum change in cm to count as movement (default: 2.0)

    Returns:
        List of events with added fields:
            event_type: "up_stable", "down_stable", "moving_up", "moving_down", "unknown", or "error"
            position: "up", "down", "between", or None (based on current height)
            distance_change_cm: Change from previous reading (None for first/errors)
            prev_seq: Sequence number of previous reading used for comparison
    """
    classified = []

    def get_position(distance_cm):
        """Determine position based on height ranges."""
        if distance_cm is None:
            return None
        if down_range_cm[0] <= distance_cm <= down_range_cm[1]:
            return "down"
        elif up_range_cm[0] <= distance_cm <= up_range_cm[1]:
            return "up"
        else:
            return "between"

    for i, event in enumerate(event_log):
        # Start with copy of original event
        classified_event = {**event}

        # Handle invalid readings
        if not event["is_valid"] or event["distance_cm"] is None:
            classified_event["event_type"] = "error"
            classified_event["position"] = None
            classified_event["distance_change_cm"] = None
            classified_event["prev_seq"] = None
            classified.append(classified_event)
            continue

        # Determine current position
        position = get_position(event["distance_cm"])
        classified_event["position"] = position

        # Find previous valid reading
        prev_event = None
        for j in range(i - 1, -1, -1):
            if event_log[j]["is_valid"] and event_log[j]["distance_cm"] is not None:
                prev_event = event_log[j]
                break

        # First reading or no previous valid reading
        if prev_event is None:
            classified_event["event_type"] = f"{position}_stable" if position in ("up", "down") else "unknown"
            classified_event["distance_change_cm"] = None
            classified_event["prev_seq"] = None
            classified.append(classified_event)
            continue

        # Calculate distance change
        distance_change = event["distance_cm"] - prev_event["distance_cm"]
        classified_event["distance_change_cm"] = round(distance_change, 1)
        classified_event["prev_seq"] = prev_event["seq"]

        # Classify based on position and change
        if abs(distance_change) < movement_threshold_cm:
            # Stable - use position to determine type
            if position == "up":
                classified_event["event_type"] = "up_stable"
            elif position == "down":
                classified_event["event_type"] = "down_stable"
            else:
                classified_event["event_type"] = "unknown"
        elif distance_change > 0:
            classified_event["event_type"] = "moving_up"
        else:
            classified_event["event_type"] = "moving_down"

        classified.append(classified_event)

    return classified


def plot_movement(classified_log, target_date=None, show_ranges=True, down_range_cm=(65, 80), up_range_cm=(105, 125)):
    """
    Plot desk height over time.

    Args:
        classified_log: List of classified events
        target_date: Date to plot (str "YYYY-MM-DD" or date object). None = all data
        show_ranges: Whether to show up/down range bands (default: True)
        down_range_cm: Tuple (min, max) for sitting range visualization
        up_range_cm: Tuple (min, max) for standing range visualization
    """
    # Filter by date if specified
    if target_date is not None:
        if isinstance(target_date, str):
            target_date = target_date
        elif isinstance(target_date, date):
            target_date = target_date.strftime("%Y-%m-%d")

        filtered = [e for e in classified_log if e["date"] == target_date]
    else:
        filtered = classified_log

    if not filtered:
        print(f"No data found for {target_date}")
        return

    # Extract valid readings
    valid_events = [e for e in filtered if e["is_valid"] and e["distance_cm"] is not None]

    if not valid_events:
        print("No valid readings to plot")
        return

    # Parse times and heights
    times = [datetime.strptime(e["timestamp"], "%Y-%m-%d %H:%M:%S") for e in valid_events]
    heights = [e["distance_cm"] for e in valid_events]

    # Create plot
    fig, ax = plt.subplots(figsize=(12, 6))

    # Plot height ranges as background bands
    if show_ranges:
        ax.axhspan(down_range_cm[0], down_range_cm[1], alpha=0.2, color='blue', label='Down range')
        ax.axhspan(up_range_cm[0], up_range_cm[1], alpha=0.2, color='green', label='Up range')

    # Plot the height line
    ax.plot(times, heights, 'b-', linewidth=1, alpha=0.7)
    ax.scatter(times, heights, c='blue', s=5, alpha=0.5)

    # Labels and formatting
    ax.set_xlabel('Time')
    ax.set_ylabel('Height (cm)')
    title = f'Desk Height Over Time'
    if target_date:
        title += f' - {target_date}'
    ax.set_title(title)
    ax.legend(loc='upper right')
    ax.grid(True, alpha=0.3)

    # Format x-axis
    fig.autofmt_xdate()

    plt.tight_layout()
    plt.show()


def get_daily_summary(classified_log, target_date=None):
    """
    Generate a summary for a specific day.

    Args:
        classified_log: List of classified events
        target_date: Date to summarize (str "YYYY-MM-DD", date object, or None for today)

    Returns:
        Dictionary with daily statistics
    """
    # Default to today
    if target_date is None:
        target_date = date.today().strftime("%Y-%m-%d")
    elif isinstance(target_date, date):
        target_date = target_date.strftime("%Y-%m-%d")

    # Filter events for target date
    day_events = [e for e in classified_log if e["date"] == target_date]

    if not day_events:
        return {
            "date": target_date,
            "error": "No data found for this date"
        }

    valid_events = [e for e in day_events if e["is_valid"] and e["distance_cm"] is not None]

    # Count event types
    up_stable = len([e for e in day_events if e["event_type"] == "up_stable"])
    down_stable = len([e for e in day_events if e["event_type"] == "down_stable"])
    moving_up = len([e for e in day_events if e["event_type"] == "moving_up"])
    moving_down = len([e for e in day_events if e["event_type"] == "moving_down"])
    errors = len([e for e in day_events if e["event_type"] == "error"])

    # Calculate time in each position (based on reading count * interval)
    # Assuming 5 second intervals
    interval_sec = 5
    up_time_min = (up_stable * interval_sec) / 60
    down_time_min = (down_stable * interval_sec) / 60

    # Count transitions (moving_up or moving_down after stable)
    transitions = moving_up + moving_down

    # Height statistics
    heights = [e["distance_cm"] for e in valid_events]
    min_height = min(heights) if heights else None
    max_height = max(heights) if heights else None
    avg_height = round(sum(heights) / len(heights), 1) if heights else None

    # Time range
    first_time = day_events[0]["time"] if day_events else None
    last_time = day_events[-1]["time"] if day_events else None

    summary = {
        "date": target_date,
        "time_range": f"{first_time} - {last_time}",
        "total_readings": len(day_events),
        "valid_readings": len(valid_events),
        "errors": errors,
        "transitions": transitions,
        "time_standing_min": round(up_time_min, 1),
        "time_sitting_min": round(down_time_min, 1),
        "standing_percentage": round((up_time_min / (up_time_min + down_time_min) * 100), 1) if (up_time_min + down_time_min) > 0 else 0,
        "height_min_cm": min_height,
        "height_max_cm": max_height,
        "height_avg_cm": avg_height
    }

    return summary


def print_daily_summary(classified_log, target_date=None):
    """Print a formatted daily summary."""
    summary = get_daily_summary(classified_log, target_date)

    if "error" in summary:
        print(f"\n{summary['error']} ({summary['date']})")
        return

    print(f"\n{'='*50}")
    print(f"Daily Summary: {summary['date']}")
    print(f"{'='*50}")
    print(f"Time range:        {summary['time_range']}")
    print(f"Total readings:    {summary['total_readings']} ({summary['errors']} errors)")
    print(f"")
    print(f"Transitions:       {summary['transitions']}")
    print(f"Time standing:     {summary['time_standing_min']} min ({summary['standing_percentage']}%)")
    print(f"Time sitting:      {summary['time_sitting_min']} min")
    print(f"")
    print(f"Height range:      {summary['height_min_cm']} - {summary['height_max_cm']} cm")
    print(f"Average height:    {summary['height_avg_cm']} cm")
    print(f"{'='*50}")


# Example usage
if __name__ == "__main__":
    # Sample event log
    with open(r"../data/dummy_sensor_data_events.json") as f:
        sample_event_log = json.load(f)

    # Define height ranges
    DOWN_RANGE = (70, 80)
    UP_RANGE = (100, 120)

    # Classify with custom height ranges
    classified_log = classify_events(
        sample_event_log,
        down_range_cm=DOWN_RANGE,
        up_range_cm=UP_RANGE,
        movement_threshold_cm=2.0
    )

    # Get available dates
    dates = sorted(set(e["date"] for e in classified_log))
    print(f"Available dates: {dates[0]} to {dates[-1]}")

    # Print summary for first available date
    print_daily_summary(classified_log, dates[0])

    # Plot movement for first available date
    plot_movement(
        classified_log,
        target_date=dates[0],
        down_range_cm=DOWN_RANGE,
        up_range_cm=UP_RANGE
    )