# 模型权重说明

本目录只放训练完成后的模型权重和导出模型，不放训练数据。

- `pest_best.pt`：病虫害检测模型，输出类别、bbox、confidence
- `quality_best.pt`：品质优劣分类模型，输出 `premium/good/normal/defective/rotten`
- `ripeness_best.pt`：成熟度模型，输出 `ripe/unripe/overripe`
- `size_best.pt`：可选果实检测/大小扩展模型

当前大小分级默认由 `backend/services/size_service.py` 实现：优先使用果实 bbox，计算等效直径；可传入 `pixels_per_mm` 做毫米换算。没有标定参数时返回相对 `small/medium/large`。

注意：`.pt` 和 `.onnx` 权重不建议提交到 Git，除非明确需要交付模型文件。
