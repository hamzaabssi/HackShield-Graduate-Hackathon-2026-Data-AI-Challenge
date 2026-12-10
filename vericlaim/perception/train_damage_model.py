
from pathlib import Path
import torch
from ultralytics import YOLO

# Project paths
ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "data" / "vehide_yolo" / "dataset.yaml"
RUNS = ROOT / "runs" / "detect"

def main():
    # Check GPU
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU is not available!")

    if not DATASET.exists():
        raise FileNotFoundError(f"Dataset not found: {DATASET}")

    print("GPU:", torch.cuda.get_device_name(0))
    print("Dataset:", DATASET)

    # Load a lightweight pretrained YOLO model
    model = YOLO("yolo11n.pt")

    # Train on VehiDE
    model.train(
        data=str(DATASET),
        epochs=50,
        imgsz=640,
        batch=2,
        device=0,
        workers=2,
        patience=15,
        amp=True,
        cache=False,
        project=str(RUNS),
        name="vehide_yolo11n",
        exist_ok=True
    )

    print("\nTraining completed!")
    print("Best model:", model.trainer.best)

if __name__ == "__main__":
    main()
