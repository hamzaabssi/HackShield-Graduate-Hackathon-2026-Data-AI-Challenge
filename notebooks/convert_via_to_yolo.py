"""Convertit VehiDE JSON (format custom) → YOLO segmentation."""
import json
import shutil
from pathlib import Path
from PIL import Image

# ⚠️ À ADAPTER selon le résultat de l'inspection des classes
# Mapping des classes VehiDE (vietnamien) → ID YOLO
# Si on ne trouve qu'une seule classe, on l'appelle "damage"
CLASS_MAP = {}  # Rempli dynamiquement

def build_class_map(annotation_file):
    """Construit le mapping classe → id YOLO."""
    with open(annotation_file, encoding="utf-8") as f:
        data = json.load(f)
    classes = set()
    for entry in data.values():
        for r in entry.get("regions", []):
            cls = r.get("class")
            if cls:
                classes.add(cls)
    # Tri alphabétique pour déterminisme
    return {cls: i for i, cls in enumerate(sorted(classes))}

def get_image_size(image_path):
    """Retourne (width, height) sans charger les pixels."""
    with Image.open(image_path) as im:
        return im.size

def convert_split(annotation_file, images_dir, output_root, split_name, class_map):
    """Convertit un split (train ou val)."""
    with open(annotation_file, encoding="utf-8") as f:
        data = json.load(f)
    
    out_images = output_root / "images" / split_name
    out_labels = output_root / "labels" / split_name
    out_images.mkdir(parents=True, exist_ok=True)
    out_labels.mkdir(parents=True, exist_ok=True)
    
    converted = 0
    skipped = 0
    empty_labels = 0
    errors = []
    
    for filename, entry in data.items():
        # Image path : attention au double dossier
        img_src = images_dir / filename
        if not img_src.exists():
            # Essai avec le sous-dossier
            img_src = images_dir / "image" / filename if "validation" not in str(images_dir) else images_dir / "validation" / filename
        if not img_src.exists():
            errors.append(f"Image introuvable: {filename}")
            skipped += 1
            continue
        
        try:
            width, height = get_image_size(img_src)
        except Exception as e:
            errors.append(f"Impossible de lire {filename}: {e}")
            skipped += 1
            continue
        
        # Générer les lignes YOLO
        lines = []
        for r in entry.get("regions", []):
            cls_name = r.get("class")
            if cls_name not in class_map:
                continue
            class_id = class_map[cls_name]
            xs = r.get("all_x", [])
            ys = r.get("all_y", [])
            if len(xs) != len(ys) or len(xs) < 3:
                continue  # Polygone invalide
            
            # Normaliser entre 0 et 1
            norm = []
            for x, y in zip(xs, ys):
                nx = max(0.0, min(1.0, x / width))
                ny = max(0.0, min(1.0, y / height))
                norm.append(f"{nx:.6f} {ny:.6f}")
            
            lines.append(f"{class_id} " + " ".join(norm))
        
        # Écrire le label
        label_path = out_labels / f"{Path(filename).stem}.txt"
        label_path.write_text("\n".join(lines), encoding="utf-8")
        if not lines:
            empty_labels += 1
        
        # Copier l'image
        shutil.copy2(img_src, out_images / filename)
        converted += 1
    
    print(f"[{split_name}] Convertis : {converted} | Skip : {skipped} | Sans label : {empty_labels}")
    return errors

if __name__ == "__main__":
    # ⚠️ Chemins adaptés à ta structure locale (double dossier)
    ROOT = Path("data/vehide")
    TRAIN_ANNOS = ROOT / "0Train_via_annos.json"
    VAL_ANNOS = ROOT / "0Val_via_annos.json"
    TRAIN_IMAGES = ROOT / "image" / "image"        # ← double "image"
    VAL_IMAGES = ROOT / "validation" / "validation" # ← double "validation"
    
    OUTPUT = ROOT.parent / "vehide_yolo"
    
    # 1. Construire le mapping des classes
    class_map = build_class_map(TRAIN_ANNOS)
    print("=== CLASS MAP ===")
    for cls, idx in class_map.items():
        print(f"  {idx}: {cls}")
    
    # 2. Convertir (limité à 5 images pour test)
    print("\n=== TEST SUR 5 IMAGES ===")
    with open(TRAIN_ANNOS, encoding="utf-8") as f:
        full_data = json.load(f)
    subset = dict(list(full_data.items())[:5])
    tmp_annos = Path("data/_test_subset.json")
    tmp_annos.write_text(json.dumps(subset), encoding="utf-8")
    
    convert_split(tmp_annos, TRAIN_IMAGES, OUTPUT, "train", class_map)
    
    # 3. Vérifier
    sample_labels = list((OUTPUT / "labels" / "train").glob("*.txt"))[:2]
    print("\n=== ÉCHANTILLON DE LABELS ===")
    for lbl in sample_labels:
        print(f"\n{lbl.name}:")
        print(lbl.read_text()[:200])
    
    tmp_annos.unlink()  # cleanup