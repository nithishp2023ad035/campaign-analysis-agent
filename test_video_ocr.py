import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

sys.path.insert(
    0,
    str(ROOT / "code")
)

from agent.video_ocr import extract_video_text


# ==========================================
# TEST VIDEO
# ==========================================

video = (
    ROOT
    / "dataset"
    / "media"
    / "starbucks"
    / "scheduled-pickup-1094349916323568.mp4"
)


# ==========================================
# EXTRACT TEXT
# ==========================================

results = extract_video_text(
    video,
    interval_seconds=1
)


# ==========================================
# DISPLAY RESULTS
# ==========================================

print("\n========== STARBUCKS OCR REPORT ==========")

for item in results:

    print("\n------------------------------------------")

    print(
        "Timestamp:",
        item["timestamp_seconds"],
        "seconds"
    )

    print(
        "Region:",
        item["selected_region"]
    )

    print(
        "Confidence:",
        item["ocr_confidence"]
    )

    print(
        "Words:",
        item["word_count"]
    )

    print(
        "Text:",
        item["detected_text"]
    )

    print(
        "Evidence:",
        item["evidence_source"]
    )

    print(
        "Verified:",
        item["verified"]
    )

print("\n==========================================")