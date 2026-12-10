
import json
import os
import shutil
from pathlib import Path

from PIL import Image


BASE = Path("data/vehide")
OUTPUT = Path("data/vehide_yolo")

SPLITS = {
    "train": {
        "annotations": BASE / "0Train_via_annos.json",
        "images": BASE / "image" / "image"
    },
    "val": {
        "annotations": BASE / "0Val_via_annos.json",
        "images": BASE / "validation" / "validation"
    }
}


def create_image_link(source, destination):
    """Create a hard link to avoid duplicating the original images."""
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists():
        return

    try:
        os.link(source, destination)
    except OSError:
        # If hard links are unavailable, copy the image instead.
        shutil.copy2(source, destination)


def polygon_to_yolo(region, image_width, image_height, class_id):
    xs = region.get("all_x", [])
    ys = region.get("all_y", [])

    if len(xs) < 3 or len(xs) != len(ys):
        return None

    # Keep coordinates inside the image.
    xs = [max(0, min(float(x), image_width - 1)) for x in xs]
    ys = [max(0, min(float(y), image_height - 1)) for y in ys]

    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)

    box_width = x_max - x_min
    box_height = y_max - y_min

    if box_width <= 0 or box_height <= 0:
        return None

    x_center = (x_min + x_max) / 2 / image_width
    y_center = (y_min + y_max) / 2 / image_height
    normalized_width = box_width / image_width
    normalized_height = box_height / image_height

    return (
        f"{class_id} "
        f"{x_center:.6f} "
        f"{y_center:.6f} "
        f"{normalized_width:.6f} "
        f"{normalized_height:.6f}"
    )


def main():
    # Read both annotation files.
    datasets = {}

    for split, config in SPLITS.items():
        with open(config["annotations"], encoding="utf-8") as f:
            datasets[split] = json.load(f)

    # Build one consistent class mapping for both splits.
    classes = sorted({
        region["class"]
        for dataset in datasets.values()
        for item in dataset.values()
        for region in item.get("regions", [])
    })

    class_to_id = {
        class_name: index
        for index, class_name in enumerate(classes)
    }

    print("Class mapping:")
    for name, class_id in class_to_id.items():
        print(f"  {class_id}: {name}")

    total_images = 0
    total_boxes = 0

    for split, dataset in datasets.items():
        image_dir = SPLITS[split]["images"]
        output_images = OUTPUT / "images" / split
        output_labels = OUTPUT / "labels" / split

        output_images.mkdir(parents=True, exist_ok=True)
        output_labels.mkdir(parents=True, exist_ok=True)

        split_boxes = 0

        for key, item in dataset.items():
            image_name = item.get("name", key)
            source_image = image_dir / image_name

            if not source_image.exists():
                raise FileNotFoundError(
                    f"Image missing in {split}: {source_image}"
                )

            with Image.open(source_image) as image:
                width, height = image.size

            image_destination = output_images / image_name
            label_destination = (
                output_labels / f"{Path(image_name).stem}.txt"
            )

            create_image_link(source_image, image_destination)

            labels = []

            for region in item.get("regions", []):
                class_name = region["class"]
                class_id = class_to_id[class_name]

                label = polygon_to_yolo(
                    region, width, height, class_id
                )

                if label is not None:
                    labels.append(label)

            label_destination.write_text(
                "\n".join(labels),
                encoding="utf-8"
            )

            split_boxes += len(labels)

        total_images += len(dataset)
        total_boxes += split_boxes

        print(
            f"{split}: {len(dataset)} images, "
            f"{split_boxes} bounding boxes"
        )

    # Create YOLO dataset configuration.
    yaml_content = [
        "path: .",
        "train: images/train",
        "val: images/val",
        "names:"
    ]

    for class_id, class_name in enumerate(classes):
        yaml_content.append(f"  {class_id}: {class_name}")

    (OUTPUT / "dataset.yaml").write_text(
        "\n".join(yaml_content) + "\n",
        encoding="utf-8"
    )

    print("\nConversion completed!")
    print("Total images:", total_images)
    print("Total bounding boxes:", total_boxes)
    print("Output:", OUTPUT.resolve())


if __name__ == "__main__":
    main()
