from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import os
import logging
import requests
from config import Config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder='../frontend/build', static_url_path='')
CORS(app)

# 全局对象
config = Config()

# 检测服务URL
def get_detection_service_url():
    """获取检测服务URL"""
    return config.get("detection_service_url", "http://192.168.1.30:8081")

def proxy_to_detection_service(endpoint, method='GET', data=None):
    """代理请求到检测服务"""
    try:
        url = f"{get_detection_service_url()}{endpoint}"
        if method == 'GET':
            response = requests.get(url, timeout=30)
        elif method == 'POST':
            response = requests.post(url, json=data, timeout=30)
        else:
            return {"error": "不支持的请求方法"}, 500
        
        if response.status_code == 200:
            return response.json(), 200
        else:
            try:
                return response.json(), response.status_code
            except:
                return {"error": response.text}, response.status_code
    except requests.exceptions.Timeout:
        logger.warning(f"检测服务请求超时: {endpoint}")
        return {"error": "请求超时"}, 504
    except requests.exceptions.RequestException as e:
        logger.error(f"连接检测服务失败: {e}")
        return {"error": f"无法连接到检测服务: {str(e)}"}, 503
    except Exception as e:
        logger.error(f"代理请求失败: {e}")
        return {"error": str(e)}, 500

@app.route('/api/config', methods=['GET'])
def get_config():
    """获取配置"""
    try:
        return jsonify(config.to_dict())
    except Exception as e:
        logger.error(f"获取配置失败: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/config', methods=['POST'])
def update_config():
    """更新配置"""
    try:
        data = request.json
        if not data:
            return jsonify({"success": False, "message": "无效的配置数据"}), 400
        
        config.update(data)
        if config.save():
            logger.info("配置已更新")
            # 通知检测服务重新加载配置
            try:
                reload_result, reload_status = proxy_to_detection_service('/api/config/reload', method='POST')
                if reload_status == 200:
                    return jsonify({"success": True, "message": "配置已更新并已同步到检测服务"})
                else:
                    return jsonify({"success": True, "message": "配置已保存，但同步到检测服务失败，部分参数可能需要重启服务"})
            except:
                return jsonify({"success": True, "message": "配置已保存，检测服务可能未运行"})
        return jsonify({"success": False, "message": "保存配置失败"}), 500
    except Exception as e:
        logger.error(f"更新配置失败: {e}")
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/status', methods=['GET'])
def get_status():
    """获取服务状态（从检测服务获取）"""
    result, status_code = proxy_to_detection_service('/api/status')
    return jsonify(result), status_code

@app.route('/api/frame', methods=['GET'])
def get_frame():
    """获取单帧图片（从检测服务获取）"""
    try:
        url = f"{get_detection_service_url()}/api/frame"
        response = requests.get(url, timeout=10, stream=True)
        if response.status_code == 200:
            from flask import Response
            return Response(
                response.iter_content(chunk_size=1024),
                mimetype='image/jpeg'
            )
        else:
            return jsonify({"error": "无法获取帧"}), response.status_code
    except requests.exceptions.RequestException as e:
        logger.error(f"获取帧失败: {e}")
        return jsonify({"error": f"无法连接到检测服务: {str(e)}"}), 503

@app.route('/api/camera/restart', methods=['POST'])
def restart_camera():
    """重启摄像头（转发到检测服务）"""
    result, status_code = proxy_to_detection_service('/api/camera/restart', method='POST')
    return jsonify(result), status_code

@app.route('/api/cameras', methods=['GET'])
def get_cameras():
    """检测可用的摄像头"""
    import subprocess
    
    def get_camera_name(device_id):
        """获取摄像头设备名称"""
        dev_path = f'/dev/video{device_id}'
        if not os.path.exists(dev_path):
            return None
        
        try:
            result = subprocess.run(
                ['udevadm', 'info', '--name', dev_path, '--query=property'],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=2
            )
            if result.returncode == 0:
                # 优先使用 ID_V4L_PRODUCT
                for line in result.stdout.splitlines():
                    if line.startswith('ID_V4L_PRODUCT='):
                        name = line.split('=', 1)[1].strip()
                        # 清理名称，移除重复的品牌名
                        if 'USB Camera' in name and ':' in name:
                            parts = name.split(':')
                            if len(parts) > 1:
                                part0 = parts[0].strip()
                                part1 = parts[1].strip()
                                # 如果第一部分是第二部分的子串，只返回第一部分
                                if part0 in part1:
                                    return part0
                                # 否则返回第一部分（更简洁）
                                return part0
                        return name
                
                # 如果没有 ID_V4L_PRODUCT，使用 ID_MODEL
                for line in result.stdout.splitlines():
                    if line.startswith('ID_MODEL='):
                        return line.split('=', 1)[1]
        except Exception as e:
            logger.debug(f"获取摄像头名称失败: {e}")
        
        return None
    
    available_cameras = []
    
    # 检测所有 /dev/video* 设备
    video_devices = sorted([f for f in os.listdir('/dev') if f.startswith('video')])
    logger.info(f"找到 {len(video_devices)} 个video设备: {video_devices}")
    
    for dev_name in video_devices:
        device_id = int(dev_name.replace('video', ''))
        device_path = os.path.join('/dev', dev_name)
        
        try:
            # 获取摄像头名称（只要设备存在就获取名称）
            name = get_camera_name(device_id)
            if name and name.strip():
                # 只要有名称就添加，不管是否被占用
                available_cameras.append({
                    "id": device_id,
                    "name": name.strip()
                })
                logger.info(f"添加摄像头: {device_id} - {name.strip()}")
        except Exception as e:
            logger.warning(f"检测摄像头 {device_path} 失败: {e}")
    
    # 如果没有检测到任何摄像头，返回空列表
    logger.info(f"检测到 {len(available_cameras)} 个可用摄像头")
    return jsonify({"cameras": available_cameras})

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    """服务前端静态文件"""
    # API路由不应该被前端路由拦截
    if path.startswith('api/'):
        return jsonify({"error": "API路由未找到"}), 404
    
    if path != "" and os.path.exists(app.static_folder + '/' + path):
        return send_from_directory(app.static_folder, path)
    else:
        return send_from_directory(app.static_folder, 'index.html')

if __name__ == '__main__':
    try:
        # 启动Web服务
        port = config.get("web_port", 8080)
        logger.info(f"Web服务启动在 http://0.0.0.0:{port}")
        logger.info(f"检测服务URL: {get_detection_service_url()}")
        logger.info("注意：请先启动检测服务 (python3 detection_service.py)")
        app.run(host='0.0.0.0', port=port, threaded=True, debug=True, use_reloader=True, use_debugger=True)
    except KeyboardInterrupt:
        logger.info("收到中断信号")
    except Exception as e:
        logger.error(f"服务运行错误: {e}")
    finally:
        logger.info("Web服务已停止")
