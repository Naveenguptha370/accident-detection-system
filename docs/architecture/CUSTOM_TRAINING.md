# Custom Model Training Workflow

1. Collect authorized, anonymized road traffic footage.
2. Label `bicycle`, `car`, `motorcycle`, `bus`, `truck`, and `collision_region`.
3. Update `ai_engine/datasets/accident_dataset.yaml`.
4. Run `python ai_engine/training/train_yolo.py --epochs 80`.
5. Register resulting metrics in `model_versions` table.
