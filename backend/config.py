import json
import os
from typing import Dict, Any
from threading import Lock

class Config:
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.lock = Lock()
        self.config = self._load_default_config()
        self.load()
    
    def _load_default_config(self) -> Dict[str, Any]:
        return {
            "camera_id": 0,
            "device_mode": "cpu",
            "model_type": "n",  # n=nano, s=small, m=medium, l=large, x=xlarge
            "api_url": "",
            "api_token": "",
            "upload_interval": 1.0,
            "model_path": None,
            "web_port": 8080,
            "detection_port": 8081,
            "detection_service_url": "http://192.168.1.30:8081",
            "detection_conf_threshold": 0.5,
            "keypoint_conf_threshold": 0.3,
            "min_keypoints": 5
        }
    
    def load(self) -> Dict[str, Any]:
        """加载配置文件"""
        with self.lock:
            if os.path.exists(self.config_file):
                try:
                    with open(self.config_file, 'r', encoding='utf-8') as f:
                        loaded = json.load(f)
                        self.config.update(loaded)
                except Exception as e:
                    print(f"加载配置失败: {e}")
            return self.config.copy()
    
    def save(self) -> bool:
        """保存配置到文件"""
        with self.lock:
            try:
                with open(self.config_file, 'w', encoding='utf-8') as f:
                    json.dump(self.config, f, indent=2, ensure_ascii=False)
                return True
            except Exception as e:
                print(f"保存配置失败: {e}")
                return False
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置项"""
        with self.lock:
            return self.config.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """设置配置项"""
        with self.lock:
            self.config[key] = value
    
    def update(self, new_config: Dict[str, Any]) -> None:
        """更新配置"""
        with self.lock:
            self.config.update(new_config)
    
    def to_dict(self) -> Dict[str, Any]:
        """返回配置字典的副本"""
        with self.lock:
            return self.config.copy()

