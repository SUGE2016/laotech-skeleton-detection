#!/usr/bin/env python3
"""
独立的视频抓取和识别服务
负责摄像头采集、骨架检测和数据上传
"""
import os
import warnings
import signal
import sys
import logging
import threading
import time
from flask import Flask, jsonify, Response
from flask_cors import CORS

# 在导入其他模块之前禁用NNPACK警告（必须在最前面）
os.environ['PYTHONWARNINGS'] = 'ignore'
os.environ['PYTORCH_WARN_LEVEL'] = 'ERROR'
warnings.filterwarnings('ignore')
warnings.filterwarnings('ignore', message='.*NNPACK.*')
warnings.filterwarnings('ignore', category=UserWarning)
warnings.filterwarnings('ignore', category=RuntimeWarning)

import cv2
from config import Config
from camera import Camera
from detector import Detector
from uploader import Uploader

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# 全局对象
config = Config()
camera: Camera = None
detector: Detector = None
uploader: Uploader = None
frame_id = 0
frame_id_lock = threading.Lock()

# FPS统计
fps_count = 0
fps_last_time = time.time()
fps_current = 0.0
fps_lock = threading.Lock()

# 检测结果缓存
latest_detections = []
detections_lock = threading.Lock()

# 已绘制骨架的帧缓存
latest_frame_with_skeleton = None
latest_frame_lock = threading.Lock()

# 检测循环控制
detection_running = False

def stop_services():
    """停止服务"""
    global camera, uploader, detection_running
    logger.info("停止检测服务...")
    
    detection_running = False
    
    if camera:
        try:
            camera.stop()
        except Exception as e:
            logger.error(f"停止摄像头失败: {e}")
    if uploader:
        try:
            uploader.stop()
        except Exception as e:
            logger.error(f"停止上传器失败: {e}")

def detection_loop():
    """独立的检测循环 - 持续运行，不依赖前端请求"""
    global frame_id, fps_count, fps_last_time, fps_current, latest_detections, latest_frame_with_skeleton, detection_running
    
    detection_running = True
    logger.info("检测循环开始运行")
    
    while detection_running:
        try:
            if not camera or not camera.running:
                time.sleep(0.1)
                continue
            
            if not detector:
                time.sleep(0.1)
                continue
            
            # 获取最新帧
            frame = camera.get_frame_array()
            if frame is None:
                time.sleep(0.01)
                continue
            
            # 每次循环都从配置读取参数（支持动态更新）
            conf_threshold = config.get("detection_conf_threshold", 0.5)
            keypoint_conf_threshold = config.get("keypoint_conf_threshold", 0.3)
            min_keypoints = config.get("min_keypoints", 5)
            
            # 执行检测
            detections = detector.detect(
                frame,
                conf_threshold=conf_threshold,
                keypoint_conf_threshold=keypoint_conf_threshold,
                min_keypoints=min_keypoints
            )
            
            # 绘制骨架
            frame_with_skeleton = draw_skeleton(frame.copy(), detections)
            
            # 编码为JPEG
            ret, buffer = cv2.imencode('.jpg', frame_with_skeleton)
            if ret:
                # 更新缓存
                with latest_frame_lock:
                    latest_frame_with_skeleton = buffer.tobytes()
            
            # 更新检测结果缓存
            with detections_lock:
                latest_detections = detections
            
            # 更新FPS统计
            with fps_lock:
                fps_count += 1
                current_time = time.time()
                elapsed = current_time - fps_last_time
                if elapsed >= 1.0:
                    fps_current = fps_count / elapsed
                    fps_count = 0
                    fps_last_time = current_time
            
            # 如果有检测结果，上传
            if detections and uploader:
                with frame_id_lock:
                    frame_id += 1
                    current_frame_id = frame_id
                
                # 获取frame尺寸用于格式化结果
                frame_shape = frame.shape if frame is not None else None
                result = detector.format_result(detections, current_frame_id, frame_shape)
                uploader.enqueue(result)
            
        except Exception as e:
            logger.error(f"检测循环错误: {e}")
            time.sleep(0.1)
    
    logger.info("检测循环已停止")

def init_services():
    """初始化服务"""
    global camera, detector, uploader
    
    # 停止旧服务
    stop_services()
    
    try:
        # 初始化摄像头
        camera_id = config.get("camera_id", 0)
        camera = Camera(camera_id)
        logger.info(f"初始化摄像头: {camera_id}")
        
        # 初始化检测器
        try:
            model_path = config.get("model_path")
            device_mode = config.get("device_mode", "cpu")
            model_type = config.get("model_type", "n")
            detector = Detector(model_path, device_mode, model_type)
            logger.info(f"检测器初始化成功 (模型: yolov8{model_type}-pose, 设备: {device_mode})")
        except Exception as e:
            logger.error(f"初始化检测器失败: {e}")
            detector = None
        
        # 初始化上传器
        api_url = config.get("api_url", "")
        api_token = config.get("api_token", "")
        upload_interval = config.get("upload_interval", 1.0)
        uploader = Uploader(api_url, api_token, upload_interval)
        logger.info(f"上传器初始化: URL={api_url}, 间隔={upload_interval}s")
        
        # 启动服务
        if camera:
            if not camera.start():
                logger.error(f"摄像头启动失败 (ID: {camera_id})，请检查摄像头是否可用或被占用")
            else:
                logger.info(f"摄像头启动成功 (ID: {camera_id})")
        
        if uploader:
            uploader.start()
            logger.info("上传器已启动")
        
        # 启动独立的检测循环线程
        detection_thread = threading.Thread(target=detection_loop, daemon=True)
        detection_thread.start()
        logger.info("检测循环线程已启动")
            
    except Exception as e:
        logger.error(f"初始化服务失败: {e}")

@app.route('/api/status', methods=['GET'])
def get_status():
    """获取服务状态"""
    stats = uploader.get_stats() if uploader else {}
    
    device_mode = config.get("device_mode", "cpu")
    camera_id = config.get("camera_id", 0)
    
    # 获取当前摄像头名称
    camera_name = f"摄像头 {camera_id}"
    try:
        import subprocess
        import os
        
        def get_camera_name(device_path):
            """通过udevadm获取摄像头设备名称"""
            try:
                cmd = ["udevadm", "info", "--name=" + device_path, "--query=property"]
                output = subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode('utf-8')
                
                for line in output.splitlines():
                    if line.startswith("ID_V4L_PRODUCT="):
                        name = line.split("=", 1)[1]
                        if "USB Camera" in name and ":" in name:
                            parts = name.split(":")
                            if len(parts) > 1 and parts[0].strip() in parts[1].strip():
                                return parts[0].strip()
                        return name
                
                for line in output.splitlines():
                    if line.startswith("ID_MODEL="):
                        return line.split("=", 1)[1]
                
                return None
            except Exception:
                return None
        
        dev_path = f'/dev/video{camera_id}'
        if os.path.exists(dev_path):
            name = get_camera_name(dev_path)
            if name:
                camera_name = name
    except Exception as e:
        logger.debug(f"获取摄像头名称失败: {e}")
    
    # 获取当前FPS
    with fps_lock:
        current_fps = fps_current
    
    # 获取摄像头错误信息
    camera_error = None
    if camera and not camera.running:
        camera_error = camera.error_message or "摄像头未运行，原因未知"
    
    # 获取当前检测人数
    with detections_lock:
        person_count = len(latest_detections)
    
    status = {
        "camera_running": camera.running if camera else False,
        "detector_ready": detector is not None,
        "uploader_ready": uploader is not None,
        "device_mode": device_mode,
        "model_type": config.get("model_type", "n"),
        "camera_id": camera_id,
        "camera_name": camera_name,
        "frame_id": frame_id,
        "fps": round(current_fps, 1),
        "person_count": person_count,
        "camera_error": camera_error,
        "upload_stats": stats
    }
    return jsonify(status)

def draw_skeleton(frame, detections):
    """在图片上绘制骨架"""
    if not detections:
        return frame
    
    # 骨架连接定义
    connections = [
        (0, 1), (0, 2), (1, 3), (2, 4),  # 头部
        (5, 6),  # 肩膀
        (5, 7), (7, 9),  # 左臂
        (6, 8), (8, 10),  # 右臂
        (5, 11), (6, 12),  # 躯干
        (11, 12),  # 臀部
        (11, 13), (13, 15),  # 左腿
        (12, 14), (14, 16)   # 右腿
    ]
    
    for detection in detections:
        keypoints = detection.get('keypoints', [])
        
        # 绘制骨架连线
        for (i, j) in connections:
            if i < len(keypoints) and j < len(keypoints):
                kp1 = keypoints[i]
                kp2 = keypoints[j]
                if kp1.get('confidence', 0) > 0.5 and kp2.get('confidence', 0) > 0.5:
                    x1, y1 = int(kp1['x']), int(kp1['y'])
                    x2, y2 = int(kp2['x']), int(kp2['y'])
                    cv2.line(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        
        # 绘制关键点
        for kp in keypoints:
            if kp.get('confidence', 0) > 0.5:
                x, y = int(kp['x']), int(kp['y'])
                cv2.circle(frame, (x, y), 5, (0, 0, 255), -1)
    
    return frame

@app.route('/api/frame', methods=['GET'])
def get_frame():
    """获取最新的已绘制骨架的帧（从缓存获取，不触发新检测）"""
    try:
        # 直接从缓存获取已绘制骨架的帧
        with latest_frame_lock:
            frame_data = latest_frame_with_skeleton
        
        if frame_data:
            return Response(frame_data, mimetype='image/jpeg')
        
        # 如果缓存为空，返回原始帧（可能检测循环还未启动）
        if not camera:
            return jsonify({"error": "摄像头未初始化"}), 500
        
        if not camera.running:
            return jsonify({"error": "摄像头未运行"}), 500
        
        frame_bytes = camera.get_frame()
        if frame_bytes:
            return Response(frame_bytes, mimetype='image/jpeg')
        else:
            return jsonify({"error": "无法获取帧"}), 500
    except Exception as e:
        logger.error(f"获取帧失败: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/detections', methods=['GET'])
def get_detections():
    """获取最新检测结果"""
    try:
        if not camera or not detector:
            return jsonify({"detections": []})
        
        frame = camera.get_frame_array()
        if frame is None:
            return jsonify({"detections": []})
        
        # 从配置中获取检测参数
        conf_threshold = config.get("detection_conf_threshold", 0.5)
        keypoint_conf_threshold = config.get("keypoint_conf_threshold", 0.3)
        min_keypoints = config.get("min_keypoints", 5)
        
        detections = detector.detect(
            frame,
            conf_threshold=conf_threshold,
            keypoint_conf_threshold=keypoint_conf_threshold,
            min_keypoints=min_keypoints
        )
        return jsonify({"detections": detections})
    except Exception as e:
        logger.error(f"获取检测结果失败: {e}")
        return jsonify({"detections": [], "error": str(e)}), 500

@app.route('/api/config/reload', methods=['POST'])
def reload_config():
    """重新加载配置文件（用于前端修改配置后同步）"""
    try:
        config.load()
        logger.info("配置已重新加载")
        return jsonify({"success": True, "message": "配置已重新加载"})
    except Exception as e:
        logger.error(f"重新加载配置失败: {e}")
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/camera/restart', methods=['POST'])
def restart_camera():
    """重启摄像头"""
    global camera
    try:
        if camera:
            logger.info("正在重启摄像头...")
            camera.stop()
            time.sleep(0.5)
            if camera.start():
                logger.info("摄像头重启成功")
                return jsonify({"success": True, "message": "摄像头重启成功"})
            else:
                logger.error("摄像头重启失败")
                return jsonify({"success": False, "message": "摄像头重启失败，请检查摄像头是否可用或被占用"}), 500
        else:
            return jsonify({"success": False, "message": "摄像头未初始化"}), 500
    except Exception as e:
        logger.error(f"重启摄像头失败: {e}")
        return jsonify({"success": False, "message": str(e)}), 500

def signal_handler(sig, frame):
    """处理退出信号"""
    logger.info("收到退出信号，正在关闭检测服务...")
    stop_services()
    sys.exit(0)

if __name__ == '__main__':
    # 注册信号处理
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # 初始化服务
        init_services()
        
        # 启动检测服务API
        # 注意：检测服务不能使用热更新，因为摄像头资源无法在进程间共享
        # 修改代码后需要手动重启服务
        detection_port = config.get("detection_port", 8081)
        logger.info(f"检测服务启动在 http://0.0.0.0:{detection_port}")
        logger.info("注意：检测服务不支持热更新，修改代码后请手动重启")
        app.run(host='0.0.0.0', port=detection_port, threaded=True, debug=False, use_reloader=False)
    except Exception as e:
        logger.error(f"检测服务运行错误: {e}")
        stop_services()
        sys.exit(1)

