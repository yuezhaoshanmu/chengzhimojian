# -*- coding: utf-8 -*-
"""TTS语音播报路由"""
import os
import tempfile
import hashlib
from flask import Blueprint, request, send_file
from utils.response import error

tts_bp = Blueprint('tts', __name__, url_prefix='/api/tts')

# 缓存目录
CACHE_DIR = os.path.join(tempfile.gettempdir(), 'czmj_tts_cache')
os.makedirs(CACHE_DIR, exist_ok=True)


@tts_bp.route('', methods=['GET'])
def text_to_speech():
    """文字转语音"""
    text = request.args.get('text', '').strip()
    if not text:
        return error('文本不能为空')

    # 限制文本长度
    if len(text) > 50:
        text = text[:50]

    # 使用缓存，相同文本不重复生成
    cache_key = hashlib.md5(text.encode('utf-8')).hexdigest()
    cache_file = os.path.join(CACHE_DIR, cache_key + '.mp3')

    if os.path.exists(cache_file):
        return send_file(cache_file, mimetype='audio/mpeg')

    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang='zh-cn', slow=False)
        tts.save(cache_file)
        return send_file(cache_file, mimetype='audio/mpeg')
    except Exception as e:
        return error('语音生成失败: ' + str(e))
