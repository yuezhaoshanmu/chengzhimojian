# -*- coding: utf-8 -*-
"""统一响应工具"""
from flask import jsonify


def success(data=None, msg="success"):
    """成功响应"""
    return jsonify({"code": 0, "success": True, "msg": msg, "message": msg, "data": data})


def error(msg="error", code=1):
    """错误响应"""
    return jsonify({"code": code, "success": False, "msg": msg, "message": msg, "data": None})
