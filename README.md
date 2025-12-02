# 人体骨架检测服务

基于 YOLOv8 Pose 的实时人体骨架检测系统，支持 Web 配置界面和 API 数据上传。

## 架构

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Frontend   │────▶│ Web Server  │────▶│  Detection  │
│  (可选)     │     │   :8080     │     │   :8081     │
└─────────────┘     └─────────────┘     └─────────────┘
                                              │
                                        ┌─────┴─────┐
                                        │  Camera   │
                                        │  + YOLO   │
                                        └───────────┘
```

- **Detection Service (8081)**: 核心服务，摄像头采集 + 骨架检测 + 数据上传
- **Web Server (8080)**: API 代理 + 静态文件服务
- **Frontend**: 可选的 Web 配置界面

## 快速开始

### 1. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2. 启动服务

```bash
# 终端1：启动检测服务（核心）
cd backend
python3 detection_service.py

# 终端2：启动Web服务（可选，用于配置界面）
cd backend
python3 web_server.py
```

### 3. 访问界面

打开浏览器访问 `http://<IP>:8080`

## 配置说明

配置文件：`backend/config.json`

| 参数 | 说明 | 默认值 | 热更新 |
|------|------|--------|--------|
| `camera_id` | 摄像头设备ID | 0 | ❌ |
| `device_mode` | 运算设备 (cpu/gpu) | cpu | ❌ |
| `model_type` | 模型类型 (n/s/m/l/x) | n | ❌ |
| `detection_conf_threshold` | 人体检测置信度 | 0.5 | ✅ |
| `keypoint_conf_threshold` | 关键点置信度 | 0.3 | ✅ |
| `min_keypoints` | 最少关键点数 | 5 | ✅ |
| `api_url` | 上传API地址 | - | ❌ |
| `api_token` | Bearer Token | - | ❌ |
| `upload_interval` | 上传间隔(秒) | 1.0 | ❌ |

**模型选择：**
- `n` (Nano): 最快，精度最低
- `s` (Small): 平衡选择 ⭐推荐
- `m` (Medium): 较高精度
- `l` (Large): 高精度
- `x` (XLarge): 最高精度，最慢

## 作为系统服务运行

### 安装服务

```bash
sudo cp skeleton-detection.service /etc/systemd/system/
sudo cp skeleton-web.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable skeleton-detection skeleton-web
sudo systemctl start skeleton-detection skeleton-web
```

### 管理命令

```bash
# 查看状态
sudo systemctl status skeleton-detection

# 查看日志
sudo journalctl -u skeleton-detection -f

# 重启服务
sudo systemctl restart skeleton-detection
```

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/frame` | GET | 获取带骨架的实时画面 (JPEG) |
| `/api/status` | GET | 获取服务状态 |
| `/api/config` | GET/POST | 获取/更新配置 |
| `/api/cameras` | GET | 获取可用摄像头列表 |
| `/api/camera/restart` | POST | 重启摄像头 |

## 上传数据格式

```json
{
  "timestamp": "2024-01-01T12:00:00Z",
  "frame_id": 123,
  "detections": [{
    "person_id": 0,
    "confidence": 0.95,
    "keypoints": [
      {"name": "nose", "x": 100, "y": 200, "confidence": 0.98},
      ...
    ]
  }]
}
```

## 故障排除

**摄像头无法打开**
```bash
# 检查设备
ls /dev/video*
# 添加用户到video组
sudo usermod -a -G video $USER
```

**模型下载失败**
```bash
cd backend
python3 -c "from ultralytics import YOLO; YOLO('yolov8s-pose.pt')"
```

## 许可证

MIT
