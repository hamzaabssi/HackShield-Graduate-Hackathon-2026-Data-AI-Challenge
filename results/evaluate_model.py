
import json
import shutil
from pathlib import Path

from PIL import Image
from ultralytics import YOLO


# ==========================================
# 1. PROJECT PATHS
# ==========================================

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "vehide"
MODEL_PATH = ROOT / "models" / "best.pt"
ANNOTATIONS = DATA / "0Val_via_annos.json"

OUTPUT = ROOT / "results" / "model_evaluation"

IMAGES = OUTPUT / "images" / "val"
LABELS = OUTPUT / "labels" / "val"


# ==========================================
# 2. CHECK REQUIRED FILES
# ==========================================

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

if not ANNOTATIONS.exists():
    raise FileNotFoundError(
        f"Validation annotations not found: {ANNOTATIONS}"
    )

print("Loading YOLO model...")
model = YOLO(str(MODEL_PATH))

print("Model classes:", model.names)


# ==========================================
# 3. LOAD VALIDATION ANNOTATIONS
# ==========================================

print("\nLoading validation annotations...")

with open(ANNOTATIONS, "r", encoding="utf-8") as file:
    annotations = json.load(file)

print("Number of annotated images:", len(annotations))


# ==========================================
# 4. PREPARE CLASS MAPPING
# ==========================================

class_map = {
    name: idx
    for idx, name in model.names.items()
}

print("\nClass mapping:")
for name, idx in class_map.items():
    print(f"{idx}: {name}")


# ==========================================
# 5. FIND ORIGINAL IMAGES
# ==========================================

print("\nSearching for validation images...")

image_index = {}

for path in DATA.rglob("*"):
    if path.is_file() and path.suffix.lower() in (
        ".jpg", ".jpeg", ".png"
    ):
        image_index[path.name] = path

print("Images found:", len(image_index))


# ==========================================
# 6. CREATE YOLO VALIDATION DATASET
# ==========================================

print("\nPreparing YOLO validation dataset...")

if IMAGES.exists():
    shutil.rmtree(IMAGES.parent)

IMAGES.mkdir(parents=True, exist_ok=True)
LABELS.mkdir(parents=True, exist_ok=True)

copied = 0
missing = []

for filename, item in annotations.items():

    source = image_index.get(filename)

    if source is None:
        missing.append(filename)
        continue

    with Image.open(source) as img:
        width, height = img.size

    label_lines = []

    for region in item.get("regions", []):

        class_name = region.get("class")

        if class_name not in class_map:
            continue

        xs = region.get("all_x", [])
        ys = region.get("all_y", [])

        if not xs or not ys:
            continue

        # Convert polygon coordinates to bounding box
        x1 = max(0, min(xs))
        y1 = max(0, min(ys))
        x2 = min(width, max(xs))
        y2 = min(height, max(ys))

        if x2 <= x1 or y2 <= y1:
            continue

        # Normalize coordinates for YOLO
        x_center = ((x1 + x2) / 2) / width
        y_center = ((y1 + y2) / 2) / height

        box_width = (x2 - x1) / width
        box_height = (y2 - y1) / height

        class_id = class_map[class_name]

        label_lines.append(
            f"{class_id} "
            f"{x_center:.6f} "
            f"{y_center:.6f} "
            f"{box_width:.6f} "
            f"{box_height:.6f}"
        )

    # Copy image
    shutil.copy2(source, IMAGES / filename)

    # Save YOLO label
    label_path = LABELS / f"{Path(filename).stem}.txt"

    label_path.write_text(
        "\n".join(label_lines),
        encoding="utf-8"
    )

    copied += 1


print("\nDataset preparation completed.")
print("Images prepared:", copied)
print("Missing images:", len(missing))

if copied == 0:
    raise RuntimeError(
        "No validation images found. Check the dataset image paths."
    )


# ==========================================
# 7. CREATE DATASET YAML
# ==========================================

print("\nCreating dataset.yaml...")

yaml_content = f"""
path: {OUTPUT.as_posix()}
train: images/val
val: images/val
names:
"""

for idx, name in model.names.items():
    yaml_content += f"  {idx}: {name}\n"

yaml_path = OUTPUT / "dataset.yaml"

yaml_path.write_text(
    yaml_content,
    encoding="utf-8"
)

print("Dataset configuration saved:", yaml_path)


# ==========================================
# 8. RUN MODEL EVALUATION
# ==========================================

print("\nStarting YOLO model evaluation...")
print("This may take some time.")

metrics = model.val(
    data=str(yaml_path),
    split="val",
    imgsz=640,
    batch=2,
    device="cpu",
    plots=True,
    project=str(OUTPUT),
    name="validation",
    exist_ok=True
)


# ==========================================
# 9. DISPLAY EVALUATION METRICS
# ==========================================

precision = metrics.box.mp
recall = metrics.box.mr
map50 = metrics.box.map50
map50_95 = metrics.box.map

if precision + recall > 0:
    f1_score = (
        2 * precision * recall
    ) / (precision + recall)
else:
    f1_score = 0.0

print("\n" + "=" * 45)
print("       FINAL MODEL EVALUATION")
print("=" * 45)

print(f"Precision:       {precision:.4f}")
print(f"Recall:          {recall:.4f}")
print(f"F1-score:        {f1_score:.4f}")
print(f"mAP50:           {map50:.4f}")
print(f"mAP50-95:        {map50_95:.4f}")

print("=" * 45)

print("\nEvaluation completed!")
print("Results saved in:")
print(metrics.save_dir)
