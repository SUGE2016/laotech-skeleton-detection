import os
import warnings
import logging

# 在导入ultralytics之前禁用所有警告（必须在最前面）
os.environ['PYTHONWARNINGS'] = 'ignore'
os.environ['PYTORCH_WARN_LEVEL'] = 'ERROR'
warnings.filterwarnings('ignore')
warnings.filterwarnings('ignore', message='.*NNPACK.*')
warnings.filterwarnings('ignore', category=UserWarning)
warnings.filterwarnings('ignore', category=RuntimeWarning)

from ultralytics import YOLO
import numpy as np
from typing import List, Dict, Any, Optional
import time

# YOLO Pose关键点名称（17个关键点）
KEYPOINT_NAMES = [
    "nose", "left_eye", "right_eye", "left_ear", "right_ear",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
    "left_wrist", "right_wrist", "left_hip", "right_hip",
    "left_knee", "right_knee", "left_ankle", "right_ankle"
]

class Detector:
    # 模型类型映射
    MODEL_TYPES = {
        'n': 'yolov8n-pose.pt',  # Nano - 最快，精度最低
        's': 'yolov8s-pose.pt',  # Small - 平衡选择
        'm': 'yolov8m-pose.pt',  # Medium - 较高精度
        'l': 'yolov8l-pose.pt',  # Large - 高精度
        'x': 'yolov8x-pose.pt',  # XLarge - 最高精度
    }
    
    def __init__(self, model_path: Optional[str] = None, device_mode: str = "cpu", model_type: str = "n"):
        # 根据 model_type 确定模型路径
        if model_path is None or model_path == "":
            model_path = self.MODEL_TYPES.get(model_type, "yolov8n-pose.pt")
        
        self.model_type = model_type
        self.device_mode = device_mode.lower()
        
        # 根据设备模式设置环境
        if self.device_mode == "cpu":
            os.environ['CUDA_VISIBLE_DEVICES'] = ''
            self.device = 'cpu'
        else:
            self.device = 'cuda' if self.device_mode == "gpu" else 'cpu'
        
        try:
            self.model = YOLO(model_path)
            # 将模型移到指定设备
            if hasattr(self.model.model, 'to'):
                self.model.model.to(self.device)
            print(f"加载模型: {model_path} (设备: {self.device})")
        except Exception as e:
            print(f"加载模型失败: {e}")
            raise
    
    def set_device(self, device_mode: str):
        """更改设备模式"""
        self.device_mode = device_mode.lower()
        if self.device_mode == "cpu":
            os.environ['CUDA_VISIBLE_DEVICES'] = ''
            self.device = 'cpu'
        else:
            self.device = 'cuda' if self.device_mode == "gpu" else 'cpu'
        
        if hasattr(self.model.model, 'to'):
            self.model.model.to(self.device)
        print(f"设备模式已切换为: {self.device}")
    
    def detect(self, frame, conf_threshold=0.5, keypoint_conf_threshold=0.3, min_keypoints=5) -> List[Dict[str, Any]]:
        """检测人体骨架
        
        Args:
            frame: 输入图像
            conf_threshold: 边界框置信度阈值，默认0.5
            keypoint_conf_threshold: 关键点置信度阈值，默认0.3
            min_keypoints: 最小关键点数量，默认5
        """
        if frame is None:
            return []
        
        try:
            # 使用置信度阈值过滤检测结果
            results = self.model(frame, device=self.device, verbose=False, conf=conf_threshold)
            detections = []
            
            if results[0].keypoints is None:
                return []
            
            boxes = results[0].boxes
            keypoints = results[0].keypoints
            
            for person_id in range(len(boxes)):
                box = boxes[person_id]
                if box.cls == 0:  # 只处理人体类别
                    # 检查边界框置信度
                    box_conf = float(box.conf[0].cpu().numpy())
                    if box_conf < conf_threshold:
                        continue
                    
                    # 获取边界框
                    bbox = box.xyxy[0].cpu().numpy()
                    
                    # 获取关键点
                    if person_id < len(keypoints.data):
                        keypoints_data = keypoints.data[person_id].cpu().numpy()
                        
                        keypoint_list = []
                        valid_keypoints = 0
                        for i, kpt in enumerate(keypoints_data):
                            if i < len(KEYPOINT_NAMES):
                                kpt_conf = float(kpt[2])
                                # 只保留置信度足够高的关键点
                                if kpt_conf >= keypoint_conf_threshold:
                                    keypoint_list.append({
                                        "x": float(kpt[0]),
                                        "y": float(kpt[1]),
                                        "confidence": kpt_conf,
                                        "name": KEYPOINT_NAMES[i]
                                    })
                                    valid_keypoints += 1
                        
                        # 至少需要min_keypoints个有效关键点才认为是有效的人体检测
                        if valid_keypoints >= min_keypoints:
                            detections.append({
                                "person_id": person_id,
                                "keypoints": keypoint_list,
                                "bbox": {
                                    "x1": float(bbox[0]),
                                    "y1": float(bbox[1]),
                                    "x2": float(bbox[2]),
                                    "y2": float(bbox[3])
                                },
                                "confidence": box_conf
                            })
            
            return detections
        except Exception as e:
            print(f"检测失败: {e}")
            return []
    
    def format_result(self, detections: List[Dict[str, Any]], frame_id: int) -> Dict[str, Any]:
        """格式化检测结果为上传格式"""
        return {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "frame_id": frame_id,
            "detections": detections
        }

