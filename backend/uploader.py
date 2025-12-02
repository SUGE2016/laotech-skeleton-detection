import requests
import time
import threading
from typing import Dict, Any, Optional
from queue import Queue

class Uploader:
    def __init__(self, api_url: str, api_token: str, upload_interval: float = 1.0):
        self.api_url = api_url
        self.api_token = api_token
        self.upload_interval = upload_interval
        self.queue = Queue()
        self.running = False
        self.upload_thread: Optional[threading.Thread] = None
        self.stats = {
            "success": 0,
            "failed": 0,
            "last_upload_time": None
        }
        self.lock = threading.Lock()
    
    def start(self):
        """启动上传线程"""
        if self.running:
            return
        
        self.running = True
        self.upload_thread = threading.Thread(target=self._upload_loop, daemon=True)
        self.upload_thread.start()
    
    def stop(self):
        """停止上传"""
        self.running = False
        if self.upload_thread:
            self.upload_thread.join(timeout=2)
    
    def enqueue(self, data: Dict[str, Any]):
        """将数据加入上传队列"""
        if self.api_url:
            self.queue.put(data)
    
    def _upload_loop(self):
        """上传循环"""
        last_upload_time = 0
        
        while self.running:
            try:
                current_time = time.time()
                
                # 检查上传间隔
                if current_time - last_upload_time < self.upload_interval:
                    time.sleep(0.1)
                    continue
                
                # 从队列获取最新数据（丢弃旧数据）
                data = None
                while not self.queue.empty():
                    data = self.queue.get_nowait()
                
                if data:
                    if self._upload(data):
                        last_upload_time = current_time
                        with self.lock:
                            self.stats["success"] += 1
                            self.stats["last_upload_time"] = current_time
                    else:
                        with self.lock:
                            self.stats["failed"] += 1
                
                time.sleep(0.1)
            except Exception as e:
                print(f"上传循环错误: {e}")
                time.sleep(1)
    
    def _upload(self, data: Dict[str, Any]) -> bool:
        """执行HTTP上传"""
        if not self.api_url:
            return False
        
        try:
            headers = {
                "Content-Type": "application/json"
            }
            if self.api_token:
                headers["Authorization"] = f"Bearer {self.api_token}"
            
            response = requests.post(
                self.api_url,
                json=data,
                headers=headers,
                timeout=5
            )
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"上传失败: {e}")
            return False
    
    def update_config(self, api_url: str, api_token: str, upload_interval: float):
        """更新配置"""
        self.api_url = api_url
        self.api_token = api_token
        self.upload_interval = upload_interval
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self.lock:
            return self.stats.copy()

