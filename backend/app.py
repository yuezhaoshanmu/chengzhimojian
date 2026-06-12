# -*- coding: utf-8 -*-
"""Flask主入口 - 创建应用、注册蓝图、CORS、数据库初始化、全局异常处理、JWT校验"""
import os
import sys
from flask import Flask, request, g, jsonify, send_from_directory
from flask_cors import CORS
from utils.jwt_utils import verify_token, decode_token_without_verify
from utils.response import error as error_response

# 确保项目根目录在sys.path中
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


def create_app():
    """创建Flask应用"""
    app = Flask(__name__)

    # 加载配置
    app.config.from_object('config')

    # 确保上传、模型输出等目录存在
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['ANNOTATED_FOLDER'], exist_ok=True)
    os.makedirs(app.config['REPORT_FOLDER'], exist_ok=True)
    os.makedirs(app.config['METRICS_FOLDER'], exist_ok=True)
    os.makedirs(app.config['MODEL_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(BASE_DIR, 'instance'), exist_ok=True)

    # CORS配置
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # 初始化数据库
    from models import db
    db.init_app(app)
    with app.app_context():
        try:
            db.create_all()
            from utils.db_migration import ensure_detection_record_columns, cleanup_invalid_records

            ensure_detection_record_columns(app.logger)
            cleanup_invalid_records(app.logger)
        except Exception as exc:
            app.logger.warning(f'数据库初始化/兼容迁移/清理跳过: {exc}')

    # 注册蓝图
    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.detection import detection_bp, orange_date_bp
    from routes.pest import pest_bp
    from routes.product import product_bp
    from routes.order import order_bp
    from routes.orchard import orchard_bp
    from routes.prediction import prediction_bp
    from routes.config import config_bp
    from routes.monitor import monitor_bp
    from routes.detect import detect_bp
    from routes.alert import alert_bp
    from routes.growth import growth_bp
    from routes.maintenance import maintenance_bp
    from routes.tts import tts_bp
    from routes.ops import ops_bp
    from routes.business import business_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(detection_bp)
    app.register_blueprint(orange_date_bp)
    app.register_blueprint(pest_bp)
    app.register_blueprint(product_bp)
    app.register_blueprint(order_bp)
    app.register_blueprint(orchard_bp)
    app.register_blueprint(prediction_bp)
    app.register_blueprint(config_bp)
    app.register_blueprint(monitor_bp)
    app.register_blueprint(detect_bp)
    app.register_blueprint(alert_bp)
    app.register_blueprint(growth_bp)
    app.register_blueprint(maintenance_bp)
    app.register_blueprint(tts_bp)
    app.register_blueprint(ops_bp)
    app.register_blueprint(business_bp)

    # 不需要JWT校验的接口
    whitelist = [
        '/api/auth/login',
        '/api/auth/register',
        '/api/tts',
        '/api/products',
    ]

    @app.before_request
    def before_request():
        """请求前JWT校验"""
        # 非API请求跳过
        if not request.path.startswith('/api/'):
            return

        # uploads路径跳过
        if request.path.startswith('/uploads/'):
            return

        # 白名单接口跳过（支持前缀匹配）
        if request.path in whitelist or any(request.path.startswith(w + '/') for w in whitelist):
            return

        # OPTIONS请求跳过(CORS预检)
        if request.method == 'OPTIONS':
            return

        # 获取Token
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            g.current_user = None
            # 对于需要登录的接口，在具体路由中处理
            return

        token = auth_header[7:]
        if not token:
            g.current_user = None
            return

        # 先解码获取角色
        payload = decode_token_without_verify(token)
        if not payload:
            g.current_user = None
            return

        # 用对应密钥验证
        role = payload.get('role')
        verified = verify_token(token, role=role)
        if not verified:
            g.current_user = None
            return

        # 获取用户对象
        from models.user import User
        user = User.query.get(verified['user_id'])
        g.current_user = user

    # 全局异常处理
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"code": 404, "msg": "接口不存在", "data": None}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"code": 405, "msg": "请求方法不允许", "data": None}), 405

    @app.errorhandler(413)
    def request_entity_too_large(e):
        return jsonify({"code": 413, "msg": "上传文件过大", "data": None}), 413

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({"code": 500, "msg": "服务器内部错误", "data": None}), 500

    @app.errorhandler(Exception)
    def handle_exception(e):
        """全局异常捕获"""
        app.logger.error(f'未捕获异常: {str(e)}', exc_info=True)
        return jsonify({"code": 500, "msg": f"服务器错误: {str(e)}", "data": None}), 500

    # 提供uploads目录下的图片访问
    @app.route('/uploads/<path:filename>')
    def uploaded_file(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

    # 提供 outputs/annotated 下的推理标注图访问。
    @app.route('/outputs/<path:filename>')
    def output_file(filename):
        return send_from_directory(app.config['OUTPUT_FOLDER'], filename)

    return app


# 创建应用实例
app = create_app()

if __name__ == '__main__':
    with app.app_context():
        from models import db
        try:
            db.create_all()
            from utils.db_migration import ensure_detection_record_columns, cleanup_invalid_records

            ensure_detection_record_columns(app.logger)
            cleanup_invalid_records(app.logger)
        except Exception as exc:
            app.logger.warning(f'数据库初始化/兼容迁移/清理跳过: {exc}')

        # 预加载所有 AI 模型并打印加载成功提示
        try:
            from services.model_manager import ModelManager
            import config
            manager = ModelManager()
            for task, path in config.MODEL_PATHS.items():
                if os.path.exists(path):
                    manager.get_state(task)
            print("所有模型加载成功")
        except Exception as e:
            app.logger.warning(f'预加载模型失败: {e}')

    app.run(host='0.0.0.0', port=5000, debug=True)
