# -*- coding: utf-8 -*-
"""Web 多角色业务接口：货源市场、订单、摄像头巡检。

TODO: 后续接入真实数据库。当前使用 backend/data/web_business_store.json
做轻量持久化，便于 Web 端形成完整演示闭环，不影响现有检测/导出/模型接口。
"""
from __future__ import annotations

import json
import os
import uuid
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from flask import Blueprint, g, request

import config
from utils.response import error, success

business_bp = Blueprint("business", __name__, url_prefix="/api")

STORE_PATH = Path(config.BASE_DIR) / "data" / "web_business_store.json"

ORDER_STATUS_LABELS = {
    "pending_confirm": "待确认",
    "pending_delivery": "待发货",
    "shipping": "运输中",
    "completed": "已完成",
    "cancelled": "已取消",
    "aftersale": "售后中",
}

PRODUCT_STATUS_LABELS = {
    "draft": "草稿",
    "on_shelf": "已上架",
    "off_shelf": "已下架",
    "sold_out": "已售罄",
}


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _id(prefix: str) -> str:
    return f"{prefix}{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:4].upper()}"


def _require_user():
    user = getattr(g, "current_user", None)
    if not user:
        return None
    return user


def _default_store() -> Dict[str, Any]:
    now = datetime.now()
    return {
        "products": [],
        "orders": [],
        "cameras": [
            {
                "id": "CAM001",
                "name": "果园入口摄像头",
                "location": "信丰示范果园 / 入口节点",
                "orchard_name": "信丰示范果园",
                "online_status": "online",
                "realtime_status": "running",
                "last_heartbeat": (now - timedelta(minutes=2)).strftime("%Y-%m-%d %H:%M:%S"),
                "last_detection_time": (now - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"),
                "today_detection_count": 186,
                "dedup_count": 42,
                "no_target_count": 3,
                "abnormal_count": 1,
                "snapshot_url": "/outputs/annotated/orange_date/Texas_mite_008_20260612001655368216_b8a8424d.jpg",
                "handled": False,
            },
            {
                "id": "CAM002",
                "name": "分拣台质检摄像头",
                "location": "仓储分拣中心 / 质检台",
                "orchard_name": "分拣中心",
                "online_status": "abnormal",
                "realtime_status": "abnormal",
                "last_heartbeat": (now - timedelta(minutes=18)).strftime("%Y-%m-%d %H:%M:%S"),
                "last_detection_time": (now - timedelta(minutes=21)).strftime("%Y-%m-%d %H:%M:%S"),
                "today_detection_count": 97,
                "dedup_count": 63,
                "no_target_count": 28,
                "abnormal_count": 9,
                "snapshot_url": "/outputs/annotated/orange_date/b_16_20260612001521771866_0a86a14c.jpg",
                "handled": False,
            },
            {
                "id": "CAM003",
                "name": "果园西侧巡检摄像头",
                "location": "安远基地 / 西侧地块",
                "orchard_name": "安远基地",
                "online_status": "offline",
                "realtime_status": "stopped",
                "last_heartbeat": (now - timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S"),
                "last_detection_time": (now - timedelta(hours=5)).strftime("%Y-%m-%d %H:%M:%S"),
                "today_detection_count": 22,
                "dedup_count": 4,
                "no_target_count": 11,
                "abnormal_count": 3,
                "snapshot_url": "",
                "handled": False,
            },
        ],
        "inspection_tasks": [],
        "inspection_logs": [],
    }


def _read_store() -> Dict[str, Any]:
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not STORE_PATH.exists():
        store = _default_store()
        _write_store(store)
        return store
    try:
        store = json.loads(STORE_PATH.read_text(encoding="utf-8"))
    except Exception:
        store = _default_store()
    defaults = _default_store()
    for key, value in defaults.items():
        store.setdefault(key, value)
    return store


def _write_store(store: Dict[str, Any]) -> None:
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = STORE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, STORE_PATH)


def _public_product(product: Dict[str, Any]) -> Dict[str, Any]:
    item = deepcopy(product)
    item["status_label"] = PRODUCT_STATUS_LABELS.get(item.get("status"), item.get("status"))
    item["available"] = item.get("status") == "on_shelf" and int(item.get("stock_quantity") or 0) > 0
    return item


def _public_order(order: Dict[str, Any]) -> Dict[str, Any]:
    item = deepcopy(order)
    item["status_label"] = ORDER_STATUS_LABELS.get(item.get("status"), item.get("status"))
    return item


def _find(items: List[Dict[str, Any]], item_id: str) -> Optional[Dict[str, Any]]:
    return next((item for item in items if str(item.get("id")) == str(item_id)), None)


def _apply_product_auto_status(product: Dict[str, Any]) -> None:
    if int(product.get("stock_quantity") or 0) <= 0:
        product["stock_quantity"] = 0
        product["status"] = "sold_out"


def _append_order_log(order: Dict[str, Any], action: str, operator: str) -> None:
    order.setdefault("logs", []).append({
        "time": _now(),
        "action": action,
        "operator": operator,
    })
    order["updated_at"] = _now()


def _camera_suggestion(camera: Dict[str, Any]) -> Dict[str, str]:
    if camera.get("online_status") == "offline":
        return {
            "inspection_type": "离线排查",
            "priority": "high",
            "description": "摄像头离线时间较长，请检查供电、网络和设备状态。",
        }
    if int(camera.get("no_target_count") or 0) >= 20:
        return {
            "inspection_type": "画面模糊排查",
            "priority": "high",
            "description": "实时检测无目标次数偏高，请检查镜头角度、光线和遮挡。",
        }
    if int(camera.get("abnormal_count") or 0) >= 5:
        return {
            "inspection_type": "识别异常排查",
            "priority": "medium",
            "description": "异常识别次数偏高，请复核模型结果和现场环境。",
        }
    return {
        "inspection_type": "例行巡检",
        "priority": "normal",
        "description": "摄像头运行基本正常，建议按计划例行巡检。",
    }


def _ensure_auth():
    if not _require_user():
        return error("未登录", 401)
    return None


@business_bp.route("/market/products", methods=["GET"])
def market_products():
    if auth_error := _ensure_auth():
        return auth_error
    store = _read_store()
    products = [_public_product(item) for item in store["products"]]
    products = [item for item in products if item.get("status") == "on_shelf" and int(item.get("stock_quantity") or 0) > 0]
    return success({"records": products, "total": len(products)})


@business_bp.route("/market/products/<product_id>", methods=["GET"])
def market_product_detail(product_id):
    if auth_error := _ensure_auth():
        return auth_error
    store = _read_store()
    product = _find(store["products"], product_id)
    if not product:
        return error("商品不存在", 404)
    product["view_count"] = int(product.get("view_count") or 0) + 1
    _write_store(store)
    return success(_public_product(product))


@business_bp.route("/farmer/products", methods=["GET"])
def farmer_products():
    if auth_error := _ensure_auth():
        return auth_error
    farmer_id = request.args.get("farmer_id")
    store = _read_store()
    products = store["products"]
    if farmer_id:
        products = [item for item in products if item.get("farmer_id") == farmer_id]
    return success({"records": [_public_product(item) for item in products], "total": len(products)})


@business_bp.route("/farmer/products", methods=["POST"])
def create_farmer_product():
    if auth_error := _ensure_auth():
        return auth_error
    data = request.get_json(silent=True) or {}
    if not data.get("ai_report_id"):
        return error("商品必须关联 AI 检测报告")
    if not data.get("product_name"):
        return error("商品名称不能为空")
    now = _now()
    product = {
        **data,
        "id": _id("PROD"),
        "category": data.get("category") or "赣南脐橙",
        "status": data.get("status") or "draft",
        "stock_quantity": int(data.get("stock_quantity") or 0),
        "view_count": 0,
        "order_count": 0,
        "created_at": now,
        "updated_at": now,
    }
    _apply_product_auto_status(product)
    store = _read_store()
    store["products"].insert(0, product)
    _write_store(store)
    return success(_public_product(product), "商品已保存")


@business_bp.route("/farmer/products/<product_id>", methods=["PUT"])
def update_farmer_product(product_id):
    if auth_error := _ensure_auth():
        return auth_error
    data = request.get_json(silent=True) or {}
    store = _read_store()
    product = _find(store["products"], product_id)
    if not product:
        return error("商品不存在", 404)
    product.update(data)
    if "stock_quantity" in data:
        product["stock_quantity"] = int(data.get("stock_quantity") or 0)
    product["updated_at"] = _now()
    _apply_product_auto_status(product)
    _write_store(store)
    return success(_public_product(product), "商品已更新")


@business_bp.route("/farmer/products/<product_id>/on-shelf", methods=["POST"])
def on_shelf_product(product_id):
    if auth_error := _ensure_auth():
        return auth_error
    store = _read_store()
    product = _find(store["products"], product_id)
    if not product:
        return error("商品不存在", 404)
    if int(product.get("stock_quantity") or 0) <= 0:
        return error("库存不足，无法上架")
    product["status"] = "on_shelf"
    product["updated_at"] = _now()
    _write_store(store)
    return success(_public_product(product), "商品已上架")


@business_bp.route("/farmer/products/<product_id>/off-shelf", methods=["POST"])
def off_shelf_product(product_id):
    if auth_error := _ensure_auth():
        return auth_error
    store = _read_store()
    product = _find(store["products"], product_id)
    if not product:
        return error("商品不存在", 404)
    product["status"] = "off_shelf"
    product["updated_at"] = _now()
    _write_store(store)
    return success(_public_product(product), "商品已下架")


@business_bp.route("/merchant/orders", methods=["POST"])
def create_merchant_order():
    if auth_error := _ensure_auth():
        return auth_error
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    quantity = int(data.get("quantity") or 0)
    if quantity <= 0:
        return error("购买数量必须大于 0")
    store = _read_store()
    product = _find(store["products"], product_id)
    if not product:
        return error("商品不存在", 404)
    if product.get("status") != "on_shelf":
        return error("商品当前不可购买")
    stock = int(product.get("stock_quantity") or 0)
    if quantity > stock:
        return error("库存不足")
    now = _now()
    product["stock_quantity"] = stock - quantity
    product["order_count"] = int(product.get("order_count") or 0) + 1
    _apply_product_auto_status(product)
    product["updated_at"] = now
    unit_price = float(product.get("unit_price") or 0)
    order = {
        "id": _id("ORD"),
        "product_id": product["id"],
        "product_name": product.get("product_name"),
        "batch_no": product.get("batch_no"),
        "farmer_id": product.get("farmer_id") or "farmer_demo",
        "farmer_name": product.get("farmer_name") or "示例农户",
        "merchant_id": data.get("merchant_id") or "merchant_demo",
        "merchant_name": data.get("merchant_name") or "示例商户",
        "quantity": quantity,
        "unit": product.get("unit") or "斤",
        "unit_price": unit_price,
        "total_amount": round(unit_price * quantity, 2),
        "status": "pending_confirm",
        "quality_grade": product.get("quality_grade"),
        "maturity": product.get("maturity"),
        "size_grade": product.get("size_grade"),
        "disease_type": product.get("disease_type"),
        "disease_status": product.get("disease_status"),
        "risk_level": product.get("risk_level"),
        "confidence": product.get("confidence"),
        "ai_report_id": product.get("ai_report_id"),
        "annotated_image_url": product.get("annotated_image_url"),
        "main_image_url": product.get("main_image_url"),
        "created_at": now,
        "updated_at": now,
        "logs": [],
    }
    _append_order_log(order, "商户提交采购订单", order["merchant_name"])
    store["orders"].insert(0, order)
    _write_store(store)
    return success(_public_order(order), "订单已创建")


@business_bp.route("/merchant/orders", methods=["GET"])
def merchant_orders():
    if auth_error := _ensure_auth():
        return auth_error
    merchant_id = request.args.get("merchant_id")
    store = _read_store()
    orders = store["orders"]
    if merchant_id:
        orders = [item for item in orders if item.get("merchant_id") == merchant_id]
    return success({"records": [_public_order(item) for item in orders], "total": len(orders)})


@business_bp.route("/merchant/orders/<order_id>", methods=["GET"])
@business_bp.route("/farmer/orders/<order_id>", methods=["GET"])
def order_detail(order_id):
    if auth_error := _ensure_auth():
        return auth_error
    store = _read_store()
    order = _find(store["orders"], order_id)
    if not order:
        return error("订单不存在", 404)
    return success(_public_order(order))


@business_bp.route("/farmer/orders", methods=["GET"])
def farmer_orders():
    if auth_error := _ensure_auth():
        return auth_error
    farmer_id = request.args.get("farmer_id")
    store = _read_store()
    orders = store["orders"]
    if farmer_id:
        orders = [item for item in orders if item.get("farmer_id") == farmer_id]
    return success({"records": [_public_order(item) for item in orders], "total": len(orders)})


def _restore_stock_for_cancelled_order(store: Dict[str, Any], order: Dict[str, Any]) -> None:
    product = _find(store["products"], order.get("product_id"))
    if not product:
        return
    product["stock_quantity"] = int(product.get("stock_quantity") or 0) + int(order.get("quantity") or 0)
    if product.get("status") == "sold_out":
        product["status"] = "on_shelf"
    product["updated_at"] = _now()


def _change_order_status(order_id: str, expected: List[str], new_status: str, action: str, operator: str, restore_stock: bool = False):
    store = _read_store()
    order = _find(store["orders"], order_id)
    if not order:
        return error("订单不存在", 404)
    if order.get("status") not in expected:
        return error("当前订单状态不允许该操作")
    order["status"] = new_status
    _append_order_log(order, action, operator)
    if restore_stock:
        _restore_stock_for_cancelled_order(store, order)
    _write_store(store)
    return success(_public_order(order), "操作成功")


@business_bp.route("/merchant/orders/<order_id>/cancel", methods=["POST"])
def merchant_cancel_order(order_id):
    if auth_error := _ensure_auth():
        return auth_error
    data = request.get_json(silent=True) or {}
    operator = data.get("operator") or "示例商户"
    return _change_order_status(order_id, ["pending_confirm"], "cancelled", "商户取消订单", operator, restore_stock=True)


@business_bp.route("/merchant/orders/<order_id>/confirm-receipt", methods=["POST"])
def merchant_confirm_receipt(order_id):
    if auth_error := _ensure_auth():
        return auth_error
    data = request.get_json(silent=True) or {}
    operator = data.get("operator") or "示例商户"
    return _change_order_status(order_id, ["shipping"], "completed", "商户确认收货，订单完成", operator)


@business_bp.route("/farmer/orders/<order_id>/confirm", methods=["POST"])
def farmer_confirm_order(order_id):
    if auth_error := _ensure_auth():
        return auth_error
    data = request.get_json(silent=True) or {}
    operator = data.get("operator") or "示例农户"
    return _change_order_status(order_id, ["pending_confirm"], "pending_delivery", "农户确认订单", operator)


@business_bp.route("/farmer/orders/<order_id>/reject", methods=["POST"])
def farmer_reject_order(order_id):
    if auth_error := _ensure_auth():
        return auth_error
    data = request.get_json(silent=True) or {}
    operator = data.get("operator") or "示例农户"
    return _change_order_status(order_id, ["pending_confirm"], "cancelled", "农户拒绝订单", operator, restore_stock=True)


@business_bp.route("/farmer/orders/<order_id>/ship", methods=["POST"])
def farmer_ship_order(order_id):
    if auth_error := _ensure_auth():
        return auth_error
    data = request.get_json(silent=True) or {}
    operator = data.get("operator") or "示例农户"
    return _change_order_status(order_id, ["pending_delivery"], "shipping", "农户已发货", operator)


@business_bp.route("/ops/cameras", methods=["GET"])
def ops_cameras():
    if auth_error := _ensure_auth():
        return auth_error
    store = _read_store()
    cameras = []
    for camera in store["cameras"]:
        item = deepcopy(camera)
        item["suggestion"] = _camera_suggestion(camera)
        cameras.append(item)
    return success({"records": cameras, "total": len(cameras)})


@business_bp.route("/ops/cameras/<camera_id>", methods=["GET"])
def ops_camera_detail(camera_id):
    if auth_error := _ensure_auth():
        return auth_error
    store = _read_store()
    camera = _find(store["cameras"], camera_id)
    if not camera:
        return error("摄像头不存在", 404)
    tasks = [item for item in store["inspection_tasks"] if item.get("camera_id") == camera_id]
    item = deepcopy(camera)
    item["suggestion"] = _camera_suggestion(camera)
    item["inspection_records"] = tasks
    return success(item)


@business_bp.route("/ops/cameras/<camera_id>/mark-repaired", methods=["POST"])
def mark_camera_repaired(camera_id):
    if auth_error := _ensure_auth():
        return auth_error
    store = _read_store()
    camera = _find(store["cameras"], camera_id)
    if not camera:
        return error("摄像头不存在", 404)
    camera["handled"] = True
    camera["online_status"] = "online"
    camera["realtime_status"] = "running"
    camera["abnormal_count"] = 0
    camera["no_target_count"] = 0
    camera["last_heartbeat"] = _now()
    _write_store(store)
    return success(camera, "摄像头异常已标记处理")


@business_bp.route("/ops/inspection-tasks", methods=["GET"])
def inspection_tasks():
    if auth_error := _ensure_auth():
        return auth_error
    store = _read_store()
    return success({"records": store["inspection_tasks"], "total": len(store["inspection_tasks"])})


@business_bp.route("/ops/inspection-tasks", methods=["POST"])
def create_inspection_task():
    if auth_error := _ensure_auth():
        return auth_error
    data = request.get_json(silent=True) or {}
    camera_id = data.get("camera_id")
    if not camera_id:
        return error("请选择摄像头")
    store = _read_store()
    camera = _find(store["cameras"], camera_id)
    if not camera:
        return error("摄像头不存在", 404)
    now = _now()
    suggestion = _camera_suggestion(camera)
    task = {
        "id": _id("INS"),
        "camera_id": camera_id,
        "camera_name": camera.get("name"),
        "inspection_type": data.get("inspection_type") or suggestion["inspection_type"],
        "priority": data.get("priority") or suggestion["priority"],
        "status": "pending",
        "assignee": data.get("assignee") or "技术运维员",
        "plan_time": data.get("plan_time") or now,
        "description": data.get("description") or suggestion["description"],
        "result": "",
        "created_at": now,
        "updated_at": now,
        "logs": [{"time": now, "action": "创建巡检任务", "operator": data.get("operator") or "技术运维员"}],
    }
    store["inspection_tasks"].insert(0, task)
    store["inspection_logs"].insert(0, {"task_id": task["id"], **task["logs"][0]})
    _write_store(store)
    return success(task, "巡检任务已创建")


def _change_task(task_id: str, expected: List[str], status: str, action: str, result: str = ""):
    store = _read_store()
    task = _find(store["inspection_tasks"], task_id)
    if not task:
        return error("巡检任务不存在", 404)
    if task.get("status") not in expected:
        return error("当前巡检状态不允许该操作")
    now = _now()
    task["status"] = status
    task["updated_at"] = now
    if result:
        task["result"] = result
    log = {"time": now, "action": action, "operator": task.get("assignee") or "技术运维员"}
    task.setdefault("logs", []).append(log)
    store["inspection_logs"].insert(0, {"task_id": task_id, **log})
    if status == "completed":
        camera = _find(store["cameras"], task.get("camera_id"))
        if camera:
            camera["handled"] = True
            camera["online_status"] = "online"
            camera["realtime_status"] = "running"
            camera["last_heartbeat"] = now
    _write_store(store)
    return success(task, "操作成功")


@business_bp.route("/ops/inspection-tasks/<task_id>/start", methods=["POST"])
def start_inspection_task(task_id):
    if auth_error := _ensure_auth():
        return auth_error
    return _change_task(task_id, ["pending"], "processing", "巡检任务开始处理")


@business_bp.route("/ops/inspection-tasks/<task_id>/complete", methods=["POST"])
def complete_inspection_task(task_id):
    if auth_error := _ensure_auth():
        return auth_error
    data = request.get_json(silent=True) or {}
    return _change_task(task_id, ["pending", "processing"], "completed", "巡检任务完成", data.get("result") or "已完成现场检查并处理异常")


@business_bp.route("/ops/inspection-tasks/<task_id>/cancel", methods=["POST"])
def cancel_inspection_task(task_id):
    if auth_error := _ensure_auth():
        return auth_error
    return _change_task(task_id, ["pending", "processing"], "cancelled", "巡检任务取消")


@business_bp.route("/ops/inspection-logs", methods=["GET"])
def inspection_logs():
    if auth_error := _ensure_auth():
        return auth_error
    store = _read_store()
    return success({"records": store["inspection_logs"], "total": len(store["inspection_logs"])})
