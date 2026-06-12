# -*- coding: utf-8 -*-
"""多模型加载与缓存管理。"""

import os
import threading
from dataclasses import dataclass
from typing import Any, Dict, Optional

import config


@dataclass
class ModelState:
    task: str
    path: str
    mtime: float = 0.0
    loaded: bool = False
    model: Optional[Any] = None
    message: str = ''


class ModelManager:
    """按任务缓存 YOLO 模型，避免每次请求重复加载。"""

    _instance = None
    _instance_lock = threading.Lock()

    def __new__(cls):
        with cls._instance_lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._init_once()
        return cls._instance

    def _init_once(self):
        self._models: Dict[str, ModelState] = {}
        self._lock = threading.Lock()
        self.device = self._detect_device()

    @staticmethod
    def _detect_device():
        """优先使用 GPU；没有 torch/cuda 时自动回落 CPU。"""
        try:
            import torch

            if torch.cuda.is_available():
                return 0
        except Exception:
            pass
        return 'cpu'

    def get_state(self, task: str) -> ModelState:
        if task == 'size':
            # 大小分级目前有算法兜底，size_best.pt 只是可选扩展模型。
            model_path = config.MODEL_PATHS.get(task, '')
        else:
            model_path = config.MODEL_PATHS.get(task, '')

        with self._lock:
            if task in self._models:
                cached = self._models[task]
                current_mtime = os.path.getmtime(model_path) if model_path and os.path.exists(model_path) else 0.0
                if cached.path == model_path and cached.mtime == current_mtime:
                    return cached

            state = ModelState(task=task, path=model_path)
            if not model_path or not os.path.exists(model_path):
                state.loaded = False
                state.message = f'{task}_model_not_found'
                self._models[task] = state
                return state

            try:
                from ultralytics import YOLO

                state.model = YOLO(model_path)
                state.mtime = os.path.getmtime(model_path)
                state.loaded = True
                state.message = 'loaded'
            except Exception as exc:
                import traceback
                print(f"Error loading model {task} from {model_path}:")
                traceback.print_exc()
                state.loaded = False
                state.model = None
                state.message = f'load_failed: {exc}'

            self._models[task] = state
            return state

    def is_loaded(self, task: str) -> bool:
        """检查模型是否已加载。不主动触发加载，防止多阶段判定造成的冗余加载与响应卡顿。"""
        with self._lock:
            if task in self._models:
                return self._models[task].loaded
            return False

    def model_loaded_map(self):
        return {
            'pest_yolo': self.is_loaded('pest'),
            'pest_cls': self.is_loaded('pest_cls'),
            'quality': self.is_loaded('quality'),
            'ripeness': self.is_loaded('ripeness'),
            'size': self.is_loaded('size'),
            'orange_date_fruit': self.is_loaded('orange_date_fruit'),
            'orange_date_leaf': self.is_loaded('orange_date_leaf'),
            'orange_date_unified': self.is_loaded('orange_date_unified'),
            'orange_date_det': self.is_loaded('orange_date_det'),
            'orange_date_seg': self.is_loaded('orange_date_seg'),
        }

    def predict(self, task: str, image_path: str, **kwargs):
        state = self.get_state(task)
        if not state.loaded or state.model is None:
            return None

        predict_kwargs = {
            'source': image_path,
            'device': self.device,
            'verbose': False,
            'max_det': 20  # 限制最大检测框数量，避免暗光噪点产生大量无用微小框
        }
        # 如果是 GPU 推理，开启 half 半精度以加快推理速度
        if self.device != 'cpu':
            predict_kwargs['half'] = True

        predict_kwargs.update(kwargs)
        return state.model.predict(**predict_kwargs)

    def reset(self):
        """训练后如需热更新模型，可清空缓存。"""
        with self._lock:
            self._models.clear()
