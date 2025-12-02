import datetime
import json
import os 
import functools 
import time      

CONFIG_FILE = "app_settings.json"

try:
    from prompts import DefaultPrompts
except ImportError:
    class DefaultPrompts:
        DEFAULT_PROMPT_CHAR_SHEET = ""
        DEFAULT_PROMPT_IMAGE_DESC = ""
        DEFAULT_PROMPT_VIDEO_DESC = ""
        DEFAULT_PROMPT_SORA_10S = ""
        DEFAULT_PROMPT_SORA_15S = ""
        DEFAULT_PROMPT_SORA_5S = ""
        DEFAULT_PROMPT_MERGE_ROLES = ""
        DEFAULT_PROMPT_SCENE_SPLITTER = ""
        DEFAULT_PROMPT_TTS_JSON = "" 

# ==========================================
# 1. 语义化配色系统 (保持不变)
# ==========================================
DARK_THEME = {
    "mode": "dark",
    "bg_app": "#09090b", "bg_surface": "#18181b", "bg_input": "#27272a", "border": "#3f3f46",         
    "text": "#e4e4e7", "text_primary": "#e4e4e7", "text_dim": "#a1a1aa", "text_secondary": "#a1a1aa", 
    "accent": "#fbbf24", "brand_primary": "#fbbf24", "brand_hover": "#f59e0b",
    "status_success": "#10b981", "success": "#10b981", "status_error": "#ef4444", "error": "#ef4444"
}

LIGHT_THEME = {
    "mode": "light",
    "bg_app": "#f8fafc", "bg_surface": "#ffffff", "bg_input": "#f1f5f9", "border": "#cbd5e1",         
    "text": "#0f172a", "text_primary": "#0f172a", "text_dim": "#64748b", "text_secondary": "#64748b",
    "accent": "#3b82f6", "brand_primary": "#3b82f6", "brand_hover": "#2563eb",
    "status_success": "#059669", "success": "#059669", "status_error": "#dc2626", "error": "#dc2626"
}

COLORS = DARK_THEME

# ==========================================
# 2. 全局日志与监控系统 (保持不变)
# ==========================================
class GlobalLogger:
    def __init__(self): pass
        
    def info(self, message):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"[{ts}] {message}")
    
    def error(self, message):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"❌ [{ts}] {message}")

    def get_all_text(self): return "" 
    def clear(self): pass

logger = GlobalLogger()

def api_monitor(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        func_name = func.__name__
        start_time = time.time()
        safe_kwargs = {}
        for k, v in kwargs.items():
            if k in ["api_key"]: safe_kwargs[k] = "***"
            elif isinstance(v, str) and len(v) > 100: safe_kwargs[k] = v[:50] + "...(len:" + str(len(v)) + ")"
            else: safe_kwargs[k] = v
            
        logger.info(f"⚡ [调用] {func_name} | 参数: {safe_kwargs}")
        
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            status = "✅ 成功"
            if isinstance(result, dict) and "success" in result and not result["success"]:
                status = f"❌ 失败 ({result.get('error')})"
            elif isinstance(result, str) and ("[API Error]" in result or "Error" in result):
                status = f"❌ 失败 ({result[:50]})"
                
            logger.info(f"🏁 [结束] {func_name} | 耗时: {duration:.2f}s | 状态: {status}")
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"💥 [异常] {func_name} | 耗时: {duration:.2f}s | 错误: {str(e)}")
            raise e 
            
    return wrapper

# ==========================================
# 3. 全局配置 (核心修改区域)
# ==========================================
class AppSettings:
    def __init__(self):
        self.theme = DARK_THEME
        self._api_key = "" 
        
        # 【修改】从 provider_keys 改为 provider_settings
        # 结构示例: 
        # {
        #    "Grisai API": { "api_key": "xxx", "base_url": "xxx", "model": "xxx", "media_url": "xxx"... },
        #    "其他": { ... }
        # }
        self.provider_settings = {} 
        
        self.api_inference_url = "https://api.grsai.com/v1/chat/completions"
        self.api_inference_model = "gemini-2.5-flash" 
        
        self.api_media_url = "https://grsai.dakka.com.cn/v1/video/sora-video"
        self.api_media_query_url = "https://grsai.dakka.com.cn/v1/draw/result"
        
        self.api_nano_url = "https://grsai.dakka.com.cn/v1/draw/nano-banana"
        self.api_nano_query_url = "https://grsai.dakka.com.cn/v1/draw/result"
        
        self.api_veo_url = "https://grsai.dakka.com.cn/v1/video/veo"
        self.api_veo_query_url = "https://grsai.dakka.com.cn/v1/draw/result"
        self.proxy_url = ""
        self.smms_token = "" 
        self.background_image = None 

        # Prompt 默认值 (保持不变)
        self.prompt_char_sheet = DefaultPrompts.DEFAULT_PROMPT_CHAR_SHEET
        self.prompt_image_desc = DefaultPrompts.DEFAULT_PROMPT_IMAGE_DESC
        self.prompt_video_desc = DefaultPrompts.DEFAULT_PROMPT_VIDEO_DESC
        self.prompt_sora_5s = DefaultPrompts.DEFAULT_PROMPT_SORA_5S
        self.prompt_sora_10s = DefaultPrompts.DEFAULT_PROMPT_SORA_10S
        self.prompt_sora_15s = DefaultPrompts.DEFAULT_PROMPT_SORA_15S
        self.prompt_merge_roles = DefaultPrompts.DEFAULT_PROMPT_MERGE_ROLES
        self.prompt_scene_splitter = DefaultPrompts.DEFAULT_PROMPT_SCENE_SPLITTER
        self.prompt_tts_json = DefaultPrompts.DEFAULT_PROMPT_TTS_JSON

        self.load() 

    def load(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # 读取新版配置
                self.provider_settings = data.get('provider_settings', {})
                
                # 兼容旧版：如果发现旧的 provider_keys，尝试迁移数据 (可选，简单处理即可)
                if not self.provider_settings and 'provider_keys' in data:
                    old_keys = data.get('provider_keys', {})
                    for k, v in old_keys.items():
                        self.provider_settings[k] = {"api_key": v}

                self._api_key = data.get('_api_key', self._api_key)
                self.api_inference_url = data.get('api_inference_url', self.api_inference_url)
                self.api_inference_model = data.get('api_inference_model', self.api_inference_model)
                self.api_media_url = data.get('api_media_url', self.api_media_url)
                self.api_media_query_url = data.get('api_media_query_url', self.api_media_query_url)
                self.api_nano_url = data.get('api_nano_url', self.api_nano_url)
                self.api_nano_query_url = data.get('api_nano_query_url', self.api_nano_query_url)
                self.api_veo_url = data.get('api_veo_url', self.api_veo_url)
                self.api_veo_query_url = data.get('api_veo_query_url', self.api_veo_query_url)
                self.proxy_url = data.get('proxy_url', self.proxy_url)
                self.background_image = data.get('background_image', None)
                
                # Load Prompts
                self.prompt_char_sheet = data.get('prompt_char_sheet', self.prompt_char_sheet)
                self.prompt_image_desc = data.get('prompt_image_desc', self.prompt_image_desc)
                self.prompt_video_desc = data.get('prompt_video_desc', self.prompt_video_desc)
                self.prompt_sora_5s = data.get('prompt_sora_5s', self.prompt_sora_5s)
                self.prompt_sora_10s = data.get('prompt_sora_10s', self.prompt_sora_10s)
                self.prompt_sora_15s = data.get('prompt_sora_15s', self.prompt_sora_15s)
                self.prompt_merge_roles = data.get('prompt_merge_roles', self.prompt_merge_roles)
                self.prompt_scene_splitter = data.get('prompt_scene_splitter', self.prompt_scene_splitter)
                self.prompt_tts_json = data.get('prompt_tts_json', self.prompt_tts_json)
                
            except Exception as e:
                logger.info(f"配置加载失败: {e}")

    def save(self):
        data = {
            '_api_key': self._api_key,
            'provider_settings': self.provider_settings, # 保存全量厂商配置
            'api_inference_url': self.api_inference_url,
            'api_inference_model': self.api_inference_model,
            'api_media_url': self.api_media_url,
            'api_media_query_url': self.api_media_query_url,
            'api_nano_url': self.api_nano_url,
            'api_nano_query_url': self.api_nano_query_url,
            'api_veo_url': self.api_veo_url,
            'api_veo_query_url': self.api_veo_query_url,
            'proxy_url': self.proxy_url,
            'background_image': self.background_image,
            
            'prompt_char_sheet': self.prompt_char_sheet,
            'prompt_image_desc': self.prompt_image_desc,
            'prompt_video_desc': self.prompt_video_desc,
            'prompt_sora_5s': self.prompt_sora_5s,
            'prompt_sora_10s': self.prompt_sora_10s,
            'prompt_sora_15s': self.prompt_sora_15s,
            'prompt_merge_roles': self.prompt_merge_roles,
            'prompt_scene_splitter': self.prompt_scene_splitter,
            'prompt_tts_json': self.prompt_tts_json,
        }
        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            logger.info(f"配置保存失败: {e}")

    @property
    def api_key(self): return self._api_key
    @api_key.setter
    def api_key(self, value): self._api_key = value
    @property
    def api_inference_key(self): return self._api_key
    @api_inference_key.setter
    def api_inference_key(self, value): self._api_key = value
    @property
    def api_media_key(self): return self._api_key
    @api_media_key.setter
    def api_media_key(self, value): self._api_key = value

    def toggle_theme(self):
        self.theme = LIGHT_THEME if self.theme["mode"] == "dark" else DARK_THEME
        return self.theme

class ProjectState:
    def __init__(self):
        self.raw_script = ""
        self.clean_lines = []
        self.roles_text = ""
        self.image_prompts = []
        self.video_prompts = []
        self.tts_raw = ""   
        self.tts_json = "" 

settings = AppSettings()
project_state = ProjectState()