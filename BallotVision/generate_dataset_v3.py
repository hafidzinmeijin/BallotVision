
import csv
import random
from pathlib import Path
from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parent

from PySide6.QtGui import QImage

from app.services.ballot_profiles import (
    normalize_supervisor_page,
    supervisor_pixel_regions,
)

TEMPLATE = (
    BASE_DIR / "data" / "ballot_templates"
    / "supervisor_ballot_blank.png"
)

IMAGE_DIR = BASE_DIR / "dataset_v3" / "images"
CSV_FILE = BASE_DIR / "dataset_v3" / "sample_labels.csv"

random.seed(42)

def draw_mark(draw, box, label):

    if label == "empty":
        return

    left, top, right, bottom = box

    cx = (left + right) // 2
    cy = (top + bottom) // 2

    box_width = right - left
    box_height = bottom - top

    dimension = min(box_width, box_height)

    cx += random.randint(
        -int(box_width * 0.06),
        int(box_width * 0.06)
    )

    cy += random.randint(
        -int(box_height * 0.06),
        int(box_height * 0.06)
    )

    size = random.randint(
        int(dimension * 0.12),
        int(dimension * 0.34)
    )

    thickness = random.randint(
        max(2, int(dimension * 0.015)),
        max(3, int(dimension * 0.09))
    )

    shade = random.randint(0, 80)
    color = (shade, shade, shade)

    # Clear cross

    if label == "cross":

        draw.line(
            (cx - size, cy - size,
             cx + size, cy + size),
            fill=color,
            width=thickness
        )

        draw.line(
            (cx + size, cy - size,
             cx - size, cy + size),
            fill=color,
            width=thickness
        )

    # Unclear cross

    elif label == "uncertain":

        style = random.choice([
            "incomplete",
            "faded",
            "broken"
        ])

        if style == "faded":

            shade = random.randint(170, 225)
            color = (shade, shade, shade)

        draw.line(
            (cx - size, cy - size,
             cx + size, cy + size),
            fill=color,
            width=thickness
        )

        if style == "incomplete":

            draw.line(
                (cx + size, cy - size,
                 cx + size // 2, cy - size // 2),
                fill=color,
                width=thickness
            )

        elif style == "faded":

            draw.line(
                (cx + size, cy - size,
                 cx - size, cy + size),
                fill=color,
                width=thickness
            )

        elif style == "broken":

            draw.line(
                (cx + size, cy - size,
                 cx + 8, cy - 8),
                fill=color,
                width=thickness
            )

            draw.line(
                (cx - 8, cy + 8,
                 cx - size, cy + size),
                fill=color,
                width=thickness
            )

    # Invalid symbols

    elif label == "invalid_symbol":

        symbol = random.choice([
            "tick",
            "circle",
            "plus",
            "horizontal",
            "vertical",
            "triangle",
            "square",
            "scribble",
            "letter"
        ])

        if symbol == "tick":

            draw.line(
                [
                    (cx - size, cy),
                    (cx - size // 3, cy + size),
                    (cx + size, cy - size)
                ],
                fill=color,
                width=thickness
            )

        elif symbol == "circle":

            draw.ellipse(
                (
                    cx - size,
                    cy - size,
                    cx + size,
                    cy + size
                ),
                outline=color,
                width=thickness
            )

        elif symbol == "plus":

            draw.line(
                (cx - size, cy, cx + size, cy),
                fill=color,
                width=thickness
            )

            draw.line(
                (cx, cy - size, cx, cy + size),
                fill=color,
                width=thickness
            )

        elif symbol == "horizontal":

            draw.line(
                (cx - size, cy, cx + size, cy),
                fill=color,
                width=thickness
            )

        elif symbol == "vertical":

            draw.line(
                (cx, cy - size, cx, cy + size),
                fill=color,
                width=thickness
            )

        elif symbol == "triangle":

            draw.line(
                [
                    (cx, cy - size),
                    (cx - size, cy + size),
                    (cx + size, cy + size),
                    (cx, cy - size)
                ],
                fill=color,
                width=thickness
            )

        elif symbol == "square":

            draw.rectangle(
                (
                    cx - size,
                    cy - size,
                    cx + size,
                    cy + size
                ),
                outline=color,
                width=thickness
            )

        elif symbol == "scribble":

            points = []

            for _ in range(8):

                points.append((
                    cx + random.randint(-size, size),
                    cy + random.randint(-size, size)
                ))

            draw.line(
                points,
                fill=color,
                width=thickness
            )

        elif symbol == "letter":

            letter = random.choice([
                "A", "B", "C", "Y", "Z"
            ])

            draw.text(
                (cx - 10, cy - 10),
                letter,
                fill=color
            )


def generate():

    if not TEMPLATE.exists():
        raise FileNotFoundError(TEMPLATE)

    IMAGE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    source = QImage(str(TEMPLATE))

    if source.isNull():
        raise ValueError("Unable to open ballot template.")

    normalized, rotation, score = (
        normalize_supervisor_page(source)
    )

    if normalized.isNull() or score < 0.62:
        raise ValueError("Unable to verify ballot layout.")

    regions = supervisor_pixel_regions(normalized)

    BOXES = [
        vote_bounds
        for _, vote_bounds in regions
    ]

    if len(BOXES) != 3:
        raise ValueError("Expected three voting boxes.")

    rgb = normalized.convertToFormat(
        QImage.Format.Format_RGB888
    )

    template = Image.frombytes(
        "RGB",
        (rgb.width(), rgb.height()),
        bytes(rgb.constBits()),
        "raw",
        "RGB",
        rgb.bytesPerLine(),
        1
    )

    print("Template size:", template.size)
    print("Profile score:", score)
    print("Voting boxes:", BOXES)

    patterns = [
        ["empty", "empty", "empty"],

        ["cross", "empty", "empty"],
        ["empty", "cross", "empty"],
        ["empty", "empty", "cross"],

        ["cross", "cross", "empty"],
        ["cross", "empty", "cross"],
        ["empty", "cross", "cross"],
        ["cross", "cross", "cross"],

        ["uncertain", "empty", "empty"],
        ["empty", "uncertain", "empty"],
        ["empty", "empty", "uncertain"],

        ["invalid_symbol", "empty", "empty"],
        ["empty", "invalid_symbol", "empty"],
        ["empty", "empty", "invalid_symbol"],

        ["cross", "invalid_symbol", "empty"],
        ["invalid_symbol", "cross", "empty"],
        ["empty", "cross", "invalid_symbol"],

        ["cross", "uncertain", "empty"],
        ["uncertain", "cross", "empty"],
        ["empty", "cross", "uncertain"],

        ["invalid_symbol", "invalid_symbol", "empty"],
        ["empty", "invalid_symbol", "invalid_symbol"],

        ["uncertain", "uncertain", "empty"],
        ["empty", "uncertain", "uncertain"],

        ["invalid_symbol", "uncertain", "empty"],
    ]

    generated = 0

    with open(
        CSV_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "image_path",
            "box_1",
            "box_2",
            "box_3",
            "sample_type"
        ])

        for index in range(1000):

            filename = f"synthetic_v3_{index + 1:04d}.png"

            labels = patterns[index % len(patterns)]

            image = template.copy()
            draw = ImageDraw.Draw(image)

            for box, label in zip(BOXES, labels):
                draw_mark(draw, box, label)

            if "uncertain" in labels:

                sample_type = "needs_review"

            elif "invalid_symbol" in labels:

                sample_type = "invalid_symbol"

            elif labels.count("cross") == 1:

                sample_type = "valid_one_cross"

            elif labels.count("cross") > 1:

                sample_type = "multiple_crosses"

            else:

                sample_type = "empty"

            image.save(
    IMAGE_DIR / filename,
    compress_level=1
)

            writer.writerow([
                filename,
                *labels,
                sample_type
            ])

            generated += 1

            if generated % 25 == 0:
                print(
                    f"Generating dataset: {generated}/1000 "
                    f"({generated / 1000 * 100:.1f}%)",
                    flush=True
                )

    print("Dataset V3 generation completed.")
    print(f"New ballot images: {generated}")
    print(f"Total voting box samples: {generated * 3}")
    print(f"CSV file: {CSV_FILE}")


if __name__ == "__main__":
    generate()
