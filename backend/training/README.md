# 模型训练说明

建议先安装依赖：

```bash
cd backend
pip install -r requirements.txt
```

## 1. 准备数据集

```bash
python training/prepare_datasets.py
```

检查输出的 `datasets/processed/dataset_summary.json`，确认对应任务 `trainable=true` 后再训练。

## 2. 训练病虫害检测模型

```bash
python training/train_pest_yolo.py --epochs 50 --imgsz 640 --batch 8
```

训练完成后会复制 `best.pt` 到 `backend/models/pest_best.pt`。

## 3. 训练品质优劣分类模型

```bash
python training/train_quality_cls.py --epochs 30 --imgsz 224 --batch 16
```

训练完成后会复制 `best.pt` 到 `backend/models/quality_best.pt`。

## 4. 训练成熟度检测模型

```bash
python training/train_ripeness_yolo.py --epochs 50 --imgsz 640 --batch 8
```

如果 `ripeness_yolo/data.yaml` 或 bbox 标签不存在，脚本会提示先转换数据集。

## 5. 可选训练大小检测模型

```bash
python training/train_size_yolo.py --epochs 50 --imgsz 640 --batch 8
```

当前大小分级主要由 `services/size_service.py` 算法实现；没有真实大中小或果实 bbox 标签时无需训练该模型。

## 6. 评估与导出

```bash
python training/evaluate_models.py
python training/export_models.py --format onnx
```

评估结果输出到 `backend/outputs/metrics/`，ONNX 输出到 `backend/models/exported/`。
