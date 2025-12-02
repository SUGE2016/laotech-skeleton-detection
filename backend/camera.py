import cv2
import threading
import time
import logging
from typing import Optional, Callable

logger = logging.getLogger(__name__)

class Camera:
    def __init__(self, camera_id: int = 0):
        self.camera_id = camera_id
        self.cap: Optional[cv2.VideoCapture] = None
        self.running = False
        self.frame = None
        self.lock = threading.Lock()
        self.frame_callback: Optional[Callable] = None
        self.error_message: Optional[str] = None
    
    def start(self) -> bool:
        """启动摄像头"""
        if self.running:
            return True
        
        try:
            # 先释放可能存在的旧连接
            if self.cap:
                try:
                    self.cap.release()
                except:
                    pass
                self.cap = None
            
            # 等待一下确保资源释放
            import time
            time.sleep(0.5)  # 增加等待时间
            
            # 尝试使用设备路径
            dev_path = f'/dev/video{self.camera_id}'
            import os
            if os.path.exists(dev_path):
                self.cap = cv2.VideoCapture(dev_path)
            else:
                self.cap = cv2.VideoCapture(self.camera_id)
            
            if not self.cap.isOpened():
                error_msg = f"无法打开摄像头 {self.camera_id} (设备路径: {dev_path})，可能被占用或设备不存在"
                self.error_message = error_msg
                print(error_msg)
                logger.error(error_msg)
                if self.cap:
                    self.cap.release()
                    self.cap = None
                return False
            
            # 设置摄像头属性
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            # 测试读取一帧
            ret, frame = self.cap.read()
            if not ret or frame is None:
                error_msg = f"摄像头 {self.camera_id} 无法读取帧，设备可能不支持或已断开"
                self.error_message = error_msg
                print(error_msg)
                logger.error(error_msg)
                self.cap.release()
                self.cap = None
                return False
            
            self.running = True
            self.error_message = None  # 清除错误信息
            threading.Thread(target=self._capture_loop, daemon=True).start()
            print(f"摄像头 {self.camera_id} 启动成功")
            return True
        except Exception as e:
            error_msg = f"启动摄像头失败: {str(e)}"
            self.error_message = error_msg
            print(error_msg)
            logger.error(error_msg)
            import traceback
            traceback.print_exc()
            return False
    
    def stop(self):
        """停止摄像头"""
        self.running = False
        # 等待采集线程结束
        import time
        time.sleep(0.3)
        if self.cap:
            try:
                self.cap.release()
            except:
                pass
            self.cap = None
    
    def _capture_loop(self):
        """采集循环"""
        while self.running:
            try:
                if self.cap and self.cap.isOpened():
                    ret, frame = self.cap.read()
                    if ret and frame is not None:
                        with self.lock:
                            self.frame = frame.copy()
                        if self.frame_callback:
                            try:
                                self.frame_callback(frame)
                            except Exception as e:
                                print(f"帧回调错误: {e}")
                    else:
                        print("读取帧失败，尝试重连...")
                        time.sleep(1)
                        self._reconnect()
                else:
                    time.sleep(1)
                    self._reconnect()
            except Exception as e:
                print(f"采集循环错误: {e}")
                time.sleep(1)
    
    def _reconnect(self):
        """重连摄像头"""
        if self.cap:
            self.cap.release()
        try:
            self.cap = cv2.VideoCapture(self.camera_id)
        except Exception as e:
            print(f"重连摄像头失败: {e}")
    
    def get_frame(self) -> Optional[bytes]:
        """获取当前帧（JPEG格式）"""
        with self.lock:
            if self.frame is not None:
                ret, buffer = cv2.imencode('.jpg', self.frame)
                if ret:
                    return buffer.tobytes()
        return None
    
    def get_frame_array(self):
        """获取当前帧（numpy数组）"""
        with self.lock:
            return self.frame.copy() if self.frame is not None else None
    
    def set_frame_callback(self, callback: Callable):
        """设置帧回调函数"""
        self.frame_callback = callback

