import cv2
import pytesseract
import pandas as pd

from pathlib import Path
from pytesseract import Output


# ==========================================
# CONFIGURATION
# ==========================================

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

OCR_CONFIDENCE_THRESHOLD = 50


# ==========================================
# IMAGE PREPROCESSING
# ==========================================

def preprocess_frame(frame):

    gray = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY
    )

    height, width = gray.shape

    gray = cv2.resize(
        gray,
        (width * 2, height * 2),
        interpolation=cv2.INTER_CUBIC
    )

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    enhanced = clahe.apply(gray)

    enhanced = cv2.GaussianBlur(
        enhanced,
        (3, 3),
        0
    )

    processed = cv2.adaptiveThreshold(
        enhanced,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11
    )

    return processed


# ==========================================
# OCR WORD EXTRACTION
# ==========================================

def extract_words(data):

    words = []
    confidences = []

    for index, word in enumerate(data["text"]):

        word = word.strip()

        try:
            confidence = float(
                data["conf"][index]
            )

        except (ValueError, TypeError):
            continue

        if (
            word
            and confidence >= OCR_CONFIDENCE_THRESHOLD
        ):

            words.append(word)
            confidences.append(confidence)

    return words, confidences


# ==========================================
# RUN OCR
# ==========================================

def run_ocr(image):

    data = pytesseract.image_to_data(
        image,
        config="--oem 3 --psm 11",
        output_type=Output.DICT
    )

    return extract_words(data)


# ==========================================
# VIDEO TEXT EXTRACTION
# ==========================================

def extract_video_text(
    video_path,
    interval_seconds=1
):

    video_path = Path(video_path)

    if not video_path.exists():
        raise FileNotFoundError(video_path)

    if interval_seconds <= 0:
        raise ValueError(
            "interval_seconds must be positive"
        )

    cap = cv2.VideoCapture(
        str(video_path)
    )

    if not cap.isOpened():
        raise ValueError(
            f"Cannot open video: {video_path}"
        )

    fps = cap.get(
        cv2.CAP_PROP_FPS
    )

    frame_count = int(
        cap.get(cv2.CAP_PROP_FRAME_COUNT)
    )

    duration = (
        frame_count / fps
        if fps > 0
        else 0
    )

    results = []

    timestamp = 0

    try:

        while timestamp < duration:

            cap.set(
                cv2.CAP_PROP_POS_MSEC,
                timestamp * 1000
            )

            success, frame = cap.read()

            if not success:
                break

            # FULL FRAME OCR

            processed = preprocess_frame(
                frame
            )

            full_words, full_conf = run_ocr(
                processed
            )

            # CENTRAL REGION OCR

            height, width = frame.shape[:2]

            y1 = int(height * 0.20)
            y2 = int(height * 0.85)

            x1 = int(width * 0.05)
            x2 = int(width * 0.95)

            region = frame[
                y1:y2,
                x1:x2
            ]

            processed_region = preprocess_frame(
                region
            )

            region_words, region_conf = run_ocr(
                processed_region
            )

            # PRESERVE BOTH RESULTS

            ocr_variants = [
                ("full", full_words, full_conf),
                ("central", region_words, region_conf)
            ]

            for (
                region_name,
                detected_words,
                confidences
            ) in ocr_variants:

                if not detected_words:
                    continue

                detected_text = " ".join(
                    detected_words
                )

                average_confidence = (
                    sum(confidences) / len(confidences)
                )

                results.append({

                    "video": video_path.name,

                    "video_path": str(video_path),

                    "timestamp_seconds": timestamp,

                    "timestamp_ms": timestamp * 1000,

                    "detected_text": detected_text,

                    "ocr_confidence": round(
                        average_confidence,
                        2
                    ),

                    "word_count": len(
                        detected_words
                    ),

                    "selected_region": region_name,

                    "evidence_source": "tesseract_ocr",

                    "verified": False

                })

            timestamp += interval_seconds

    finally:

        cap.release()

    return results


# ==========================================
# ANALYZE MEDIA DIRECTORY
# ==========================================

def analyze_media_directory(
    media_directory,
    interval_seconds=1
):

    media_directory = Path(
        media_directory
    )

    all_results = []

    if not media_directory.exists():
        raise FileNotFoundError(
            f"Media directory not found: {media_directory}"
        )

    video_files = sorted(
        media_directory.rglob("*.mp4")
    )

    print(
        f"\nFound {len(video_files)} videos."
    )

    for index, video_path in enumerate(
        video_files,
        start=1
    ):

        print(
            f"\n[{index}/{len(video_files)}] "
            f"Analyzing: {video_path.name}"
        )

        try:

            results = extract_video_text(
                video_path,
                interval_seconds
            )

            all_results.extend(
                results
            )

            print(
                f"OCR records generated: {len(results)}"
            )

        except Exception as error:

            print(
                f"ERROR: {video_path.name}: {error}"
            )

    return pd.DataFrame(
        all_results
    )


# ==========================================
# MAIN EXECUTION
# ==========================================

if __name__ == "__main__":

    root = Path(
        __file__
    ).resolve().parents[2]

    media_directory = (
        root / "dataset" / "media"
    )

    output = analyze_media_directory(
        media_directory,
        interval_seconds=1
    )

    output_path = (
        root / "video_ocr_results.csv"
    )

    output.to_csv(
        output_path,
        index=False
    )

    print("\n========== OCR REPORT ==========")

    print(
        "Videos analyzed:",
        output["video"].nunique()
        if not output.empty else 0
    )

    print(
        "OCR records:",
        len(output)
    )

    print(
        "Output file:",
        output_path
    )

    print("================================")