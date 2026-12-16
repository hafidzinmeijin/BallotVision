
import csv
import random
from pathlib import Path
from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parent

TEMPLATE = (
    BASE_DIR / "dataset" / "images"
    / "01_empty_all_boxes.png"
)

IMAGE_DIR = BASE_DIR / "dataset_v2" / "images"
CSV_FILE = BASE_DIR / "dataset_v2" / "sample_labels.csv"

BOXES = [
    (1520, 238, 1665, 362),
    (1520, 455, 1665, 580),
    (1520, 672, 1665, 795),
]

random.seed(42)


def draw_mark(draw, box, label):

    if label == "empty":
        return

    left, top, right, bottom = box

    cx = (left + right) // 2
    cy = (top + bottom) // 2

    cx += random.randint(-10, 10)
    cy += random.randint(-8, 8)

    size = random.randint(18, 40)
    thickness = random.randint(2, 7)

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

    template = Image.open(TEMPLATE).convert("RGB")
    template = template.resize((1920, 1080))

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

        for index in range(500):

            filename = f"synthetic_v2_{index + 1:03d}.png"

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

            image.save(IMAGE_DIR / filename)

            writer.writerow([
                filename,
                *labels,
                sample_type
            ])

            generated += 1

    print("Dataset V2 generation completed.")
    print(f"New ballot images: {generated}")
    print(f"Total voting box samples: {generated * 3}")
    print(f"CSV file: {CSV_FILE}")


if __name__ == "__main__":
    generate()
