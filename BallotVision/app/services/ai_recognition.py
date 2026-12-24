from PIL import Image
from PySide6.QtGui import QImage

from ballot_classifier_v3 import BallotClassifier

from app.services.ballot_profiles import (
    normalize_supervisor_page,
    supervisor_pixel_regions,
)


_classifier = None

CONFIDENCE_THRESHOLD = 70.0


def classify_ballot_image(image_path):

    global _classifier

    image = QImage(str(image_path))

    if image.isNull():
        raise ValueError("Unable to open ballot image.")

    normalized, rotation, score = (
        normalize_supervisor_page(image)
    )

    if normalized.isNull() or score < 0.62:
        raise ValueError("Unsupported ballot layout.")

    regions = supervisor_pixel_regions(normalized)

    if len(regions) != 3:
        raise ValueError("Expected three voting boxes.")

    if _classifier is None:
        _classifier = BallotClassifier()

    rgb = normalized.convertToFormat(
        QImage.Format.Format_RGB888
    )

    pil_image = Image.frombytes(
        "RGB",
        (rgb.width(), rgb.height()),
        bytes(rgb.constBits()),
        "raw",
        "RGB",
        rgb.bytesPerLine(),
        1
    )

    results = []

    for position, (_, vote_bounds) in enumerate(
        regions, start=1
    ):

        crop = pil_image.crop(vote_bounds)

        prediction = _classifier.classify_crop(crop)

        results.append({
            "row": position,
            "label": prediction["label"],
            "confidence": prediction["confidence"]
        })

    labels = [
        result["label"]
        for result in results
    ]

    selected_row = None

    if any(
        result["confidence"] < CONFIDENCE_THRESHOLD
        for result in results
    ):

        status = "NEEDS REVIEW"
        reason = "Low AI prediction confidence."

    elif "uncertain" in labels:

        status = "NEEDS REVIEW"
        reason = "Unclear voting mark detected."

    elif "invalid_symbol" in labels:

        status = "INVALID"
        reason = "Possible invalid symbol detected."

    elif labels.count("cross") > 1:

        status = "INVALID"
        reason = "Multiple crosses detected."

    elif labels.count("empty") == 3:

        status = "INVALID"
        reason = "No voting mark detected."

    elif (
        labels.count("cross") == 1
        and labels.count("empty") == 2
    ):

        status = "VALID"
        reason = "Exactly one clear cross predicted."

        selected_row = labels.index("cross") + 1

    else:

        status = "NEEDS REVIEW"
        reason = "Unable to determine ballot status."

    return {
        "model": "MobileNetV2 V3",
        "status": status,
        "reason": reason,
        "selected_row": selected_row,
        "profile_score": score,
        "boxes": results,
        "experimental": True
    }