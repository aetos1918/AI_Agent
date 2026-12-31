"""
Chapter 9: Synthetic Dataset Generator
Project 2 — Offline Semantic Search Engine

Generates 500 realistic engineering test reports across 14 failure categories.
Run: uv run python src/generate_dataset.py
"""
from __future__ import annotations
import json
import random
from pathlib import Path


TEMPLATES = [
    # (title_template, summary_template, severity, category, component)
    (
        "BT Connection Dropout #{i}",
        "Bluetooth link dropped after {t}s during {activity}. RSSI: -{rssi}dBm. Code: 0x{code:04X}.",
        "high", "bluetooth", "BT-stack",
    ),
    (
        "Audio Codec Failure #{i}",
        "SBC codec negotiation failed with error 0x{code:04X}. AAC fallback attempted and failed.",
        "medium", "bluetooth", "audio-codec",
    ),
    (
        "A2DP Stream Interruption #{i}",
        "A2DP audio stream dropped after {t}s. Reconnect took {reconnect_ms}ms. RSSI: -{rssi}dBm.",
        "high", "bluetooth", "A2DP",
    ),
    (
        "Battery Capacity Degradation #{i}",
        "Measured capacity {pct}% of rated after {cycles} charge cycles. Threshold: 80%.",
        "medium", "battery", "power-mgmt",
    ),
    (
        "Charging Current Fault #{i}",
        "Charging current measured {amps:.1f}A, spec requires 1.8A minimum. Device: {device}.",
        "high", "battery", "charger",
    ),
    (
        "Firmware Flash Error #{i}",
        "Flash write failed at sector {sector}. CRC mismatch: expected 0x{crc1:08X}, got 0x{crc2:08X}.",
        "critical", "firmware", "updater",
    ),
    (
        "FW Verification Failure #{i}",
        "Post-flash verification failed. Firmware signature invalid. Rollback triggered.",
        "critical", "firmware", "updater",
    ),
    (
        "WiFi Throughput Degradation #{i}",
        "Throughput reduced to {mbps}Mbps under 2.4GHz congestion. Expected: 50Mbps.",
        "medium", "wifi", "WiFi-stack",
    ),
    (
        "Network Packet Loss #{i}",
        "Packet loss rate {pct}% during {duration}s stress test. Threshold: 5%.",
        "medium", "wifi", "WiFi-stack",
    ),
    (
        "Memory Heap Leak #{i}",
        "Heap memory growing at {rate:.1f}MB/hour in {thread} thread. 8h projection: OOM.",
        "high", "memory", "audio-stack",
    ),
    (
        "CPU Utilization Spike #{i}",
        "CPU reached {cpu_pct}% utilization during concurrent BT+WiFi. Normal: 40%.",
        "medium", "performance", "scheduler",
    ),
    (
        "Thermal Throttling #{i}",
        "CPU throttled at {temp}°C. Performance reduced by {reduction}% to prevent shutdown.",
        "medium", "thermal", "thermal-mgmt",
    ),
    (
        "AVRCP Command Delay #{i}",
        "Play/pause command latency {latency_ms}ms. Spec maximum: 100ms.",
        "low", "bluetooth", "AVRCP",
    ),
    (
        "Stack Overflow #{i}",
        "Stack overflow in {thread}. Stack size: {stack_kb}KB. Minimum required: {min_kb}KB.",
        "critical", "memory", "BT-stack",
    ),
]

ACTIVITIES = ["music playback", "phone call", "file transfer", "idle", "voice assistant"]
DEVICES = ["EarbudA", "EarbudB", "HeadsetX", "NeckbandZ"]
THREADS = ["audio-proc", "BT-RX", "codec-enc", "BT-TX", "audio-mix"]
BUILDS = [f"build-{x}" for x in range(100, 200)]


def generate_report(i: int, rng: random.Random) -> dict:
    """Generate a single synthetic test report."""
    tmpl = TEMPLATES[(i - 1) % len(TEMPLATES)]
    title = tmpl[0].replace("{i}", str(i))

    summary = tmpl[1].format(
        i=i,
        t=rng.randint(3, 120),
        activity=rng.choice(ACTIVITIES),
        rssi=rng.randint(50, 90),
        code=rng.randint(0x1000, 0xFFFF),
        reconnect_ms=rng.randint(100, 2000),
        pct=rng.randint(60, 90),
        cycles=rng.randint(50, 500),
        amps=rng.uniform(0.3, 1.5),
        device=rng.choice(DEVICES),
        sector=rng.randint(1, 100),
        crc1=rng.randint(0x10000000, 0xFFFFFFFF),
        crc2=rng.randint(0x10000000, 0xFFFFFFFF),
        mbps=rng.randint(1, 20),
        duration=rng.randint(60, 3600),
        rate=rng.uniform(0.5, 5.0),
        thread=rng.choice(THREADS),
        cpu_pct=rng.randint(70, 100),
        temp=rng.randint(60, 85),
        reduction=rng.randint(20, 50),
        latency_ms=rng.randint(100, 500),
        stack_kb=rng.randint(2, 8),
        min_kb=rng.randint(10, 20),
    )

    return {
        "id": f"RPT-{i:04d}",
        "title": title,
        "summary": summary,
        "severity": tmpl[2],
        "category": tmpl[3],
        "component": tmpl[4],
        "quality_score": rng.randint(40, 99),
        "build_id": rng.choice(BUILDS),
    }


def generate_dataset(n: int = 500, output_path: str = "data/test_reports.json") -> list[dict]:
    """Generate n synthetic test reports and save to JSON."""
    rng = random.Random(2026)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    reports = [generate_report(i, rng) for i in range(1, n + 1)]

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(reports, f, indent=2)

    # Print statistics
    from collections import Counter
    severities = Counter(r["severity"] for r in reports)
    categories = Counter(r["category"] for r in reports)

    print(f"✅ Generated {n} synthetic test reports → {output_path}")
    print(f"\nSeverity distribution:")
    for sev, count in sorted(severities.items()):
        print(f"  {sev:8s}: {count:3d} ({count/n:.0%})")
    print(f"\nCategory distribution:")
    for cat, count in sorted(categories.items()):
        print(f"  {cat:12s}: {count:3d} ({count/n:.0%})")

    return reports


if __name__ == "__main__":
    generate_dataset(500, "data/test_reports.json")
