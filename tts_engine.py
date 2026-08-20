"""
火山引擎豆包TTS 2.0 语音合成引擎
使用HTTP Chunked方式调用API
"""

import json
import base64
import uuid
import requests


class TTSEngine:
    """火山引擎豆包TTS引擎"""

    # API端点
    API_URL = "https://openspeech.bytedance.com/api/v3/tts/unidirectional"

    def __init__(self, api_key, voice_id, resource_id="seed-icl-2.0"):
        """
        初始化TTS引擎
        api_key: 火山引擎API Key
        voice_id: 音色ID（S_开头为复刻音色）
        resource_id: 资源ID，复刻音色用seed-icl-2.0，普通音色用seed-tts-2.0
        """
        self.api_key = api_key
        self.voice_id = voice_id
        self.resource_id = resource_id

    def synthesize(self, text, audio_format="mp3", sample_rate=24000):
        """
        合成语音
        text: 待合成文本
        audio_format: 音频格式 mp3/pcm/wav
        sample_rate: 采样率 8000/16000/22050/24000/32000/44100/48000
        返回: (audio_bytes, error_message)
            成功时 error_message 为 None
            失败时 audio_bytes 为 None
        """
        if not text or not text.strip():
            return None, "文本内容不能为空"

        if len(text) > 1000:
            return None, "文本长度超过1000字，请缩短后重试"

        headers = {
            "X-Api-Key": self.api_key,
            "X-Api-Resource-Id": self.resource_id,
            "X-Api-Request-Id": str(uuid.uuid4()),
            "Content-Type": "application/json",
            "Connection": "keep-alive",
        }

        payload = {
            "req_params": {
                "text": text,
                "speaker": self.voice_id,
                "model": "seed-tts-2.0-standard",
                "audio_params": {
                    "format": audio_format,
                    "sample_rate": sample_rate,
                },
            }
        }

        try:
            response = requests.post(
                self.API_URL, headers=headers, json=payload, stream=True, timeout=60
            )

            if response.status_code != 200:
                error_msg = f"HTTP {response.status_code}"
                try:
                    error_data = response.json()
                    if "message" in error_data:
                        error_msg = f"{error_msg}: {error_data['message']}"
                except Exception:
                    pass
                return None, error_msg

            audio_chunks = []
            total_chars = 0

            for line in response.iter_lines():
                if not line:
                    continue
                try:
                    if isinstance(line, bytes):
                        line = line.decode("utf-8")
                    chunk = json.loads(line)

                    code = chunk.get("code", -1)
                    if code == 20000000:
                        break
                    if code not in (0, 20000000):
                        msg = chunk.get("message", "未知错误")
                        return None, f"API错误(code={code}): {msg}"

                    if "data" in chunk and chunk["data"]:
                        audio_data = base64.b64decode(chunk["data"])
                        audio_chunks.append(audio_data)

                    if "usage" in chunk:
                        total_chars = chunk["usage"].get("text_words", 0)

                except json.JSONDecodeError:
                    continue
                except Exception as e:
                    continue

            if not audio_chunks:
                return None, "未收到音频数据，请检查API Key和音色ID是否正确"

            audio_bytes = b"".join(audio_chunks)
            return audio_bytes, None

        except requests.exceptions.Timeout:
            return None, "请求超时，请检查网络连接"
        except requests.exceptions.ConnectionError:
            return None, "无法连接服务器，请检查网络"
        except requests.exceptions.RequestException as e:
            return None, f"网络请求异常: {e}"
        except Exception as e:
            return None, f"合成失败: {e}"

    def synthesize_to_file(self, text, output_path, audio_format="mp3", sample_rate=24000):
        """
        合成语音并保存到文件
        返回: (file_path, error_message)
        """
        audio_bytes, error = self.synthesize(text, audio_format, sample_rate)
        if error:
            return None, error

        try:
            with open(output_path, "wb") as f:
                f.write(audio_bytes)
            return output_path, None
        except Exception as e:
            return None, f"文件保存失败: {e}"
