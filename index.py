import os
import sys
import io
import json
from flask import Flask, request, jsonify, send_file, send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from text_generator import generate, generate_multiple, get_character_info
from tts_engine import TTSEngine

app = Flask(__name__, static_folder=BASE_DIR, static_url_path='')

CONFIG = {
    "tts_api_key": os.environ.get("TTS_API_KEY", "5952633b-5d4e-45ff-9588-24e2f3bb63fa"),
    "tts_voice_id": os.environ.get("TTS_VOICE_ID", "S_bL2mkQuc2"),
    "tts_resource_id": os.environ.get("TTS_RESOURCE_ID", "seed-icl-2.0"),
    "api_url": os.environ.get("AI_API_URL", "https://api.deepseek.com/v1/chat/completions"),
    "api_key": os.environ.get("AI_API_KEY", ""),
    "api_model": os.environ.get("AI_MODEL", "deepseek-chat"),
}


@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/manifest.json")
def manifest():
    return send_from_directory(BASE_DIR, "manifest.json", mimetype="application/json")


@app.route("/sw.js")
def service_worker():
    return send_from_directory(BASE_DIR, "sw.js", mimetype="application/javascript")


@app.route("/icon.jpg")
def icon():
    return send_from_directory(BASE_DIR, "icon.jpg", mimetype="image/jpeg")


@app.route("/api/char_info/<character>")
def char_info(character):
    info = get_character_info(character)
    if info:
        return jsonify({"found": True, "keyword": info["keyword"]})
    return jsonify({"found": False})


@app.route("/api/generate", methods=["POST"])
def api_generate():
    data = request.json or {}
    character = data.get("character", "").strip()
    meaning = data.get("meaning", "").strip() or None
    mode = data.get("mode", "local")
    count = data.get("count", 1)

    if not character:
        return jsonify({"error": "请输入汉字"}), 400

    try:
        if mode == "api":
            if not CONFIG.get("api_key"):
                return jsonify({"error": "未配置AI模型API Key"}), 400
            api_config = {
                "api_url": CONFIG.get("api_url", ""),
                "api_key": CONFIG.get("api_key", ""),
                "model_name": CONFIG.get("api_model", ""),
            }
            text = generate(character, meaning, mode="api", api_config=api_config)
            return jsonify({"texts": [text]})
        else:
            if count > 1:
                texts = generate_multiple(character, meaning, count=count)
            else:
                texts = [generate(character, meaning, mode="local")]
            return jsonify({"texts": texts})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/tts", methods=["POST"])
def api_tts():
    data = request.json or {}
    text = data.get("text", "").strip()
    audio_format = data.get("format", "mp3")
    sample_rate = int(data.get("sample_rate", 24000))

    if not text:
        return jsonify({"error": "文本内容不能为空"}), 400

    engine = TTSEngine(
        CONFIG.get("tts_api_key", ""),
        CONFIG.get("tts_voice_id", ""),
        CONFIG.get("tts_resource_id", "seed-icl-2.0"),
    )

    audio_bytes, error = engine.synthesize(text, audio_format, sample_rate)
    if error:
        return jsonify({"error": error}), 500

    ext = audio_format if audio_format != "pcm" else "pcm"
    return send_file(
        io.BytesIO(audio_bytes),
        mimetype=f"audio/{ext}",
        as_attachment=True,
        download_name=f"shufa.{ext}",
    )


@app.route("/api/config", methods=["GET", "POST"])
def api_config():
    if request.method == "POST":
        return jsonify({"ok": True, "message": "Configuration is read-only on Vercel"})
    else:
        safe = {k: v for k, v in CONFIG.items() if k != "api_key"}
        safe["has_api_key"] = bool(CONFIG.get("api_key"))
        return jsonify(safe)
