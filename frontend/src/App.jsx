import React, { useEffect, useRef, useState } from 'react';
import { api } from './api';

const inputStyle = {
  width: '100%',
  padding: '5px 8px',
  border: '1px solid #444',
  borderRadius: '3px',
  fontSize: '12px',
  backgroundColor: '#333',
  color: '#fff',
  boxSizing: 'border-box'
};

const labelStyle = {
  display: 'block',
  marginBottom: '2px',
  color: '#aaa',
  fontSize: '11px'
};

function App() {
  const imgRef = useRef(null);
  const [imageLoaded, setImageLoaded] = useState(false);
  const [status, setStatus] = useState(null);
  const [imgInfo, setImgInfo] = useState(null);
  const [error, setError] = useState('');
  const errorCountRef = useRef(0);

  // 配置状态
  const [config, setConfig] = useState({
    camera_id: 0,
    device_mode: 'cpu',
    api_url: '',
    api_token: '',
    upload_interval: 1.0,
    detection_conf_threshold: 0.5,
    keypoint_conf_threshold: 0.3,
    min_keypoints: 5
  });
  const [cameras, setCameras] = useState([]);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [showConfig, setShowConfig] = useState(false);

  useEffect(() => {
    const img = imgRef.current;
    if (!img) return;

    // 加载配置和摄像头列表
    const loadInitialData = async () => {
      try {
        const [configRes, camerasRes] = await Promise.all([
          api.getConfig(),
          api.getCameras()
        ]);
        setConfig(configRes.data);
        setCameras(camerasRes.data.cameras || []);
      } catch (err) {
        console.error('加载初始数据失败');
      }
    };
    loadInitialData();

    // 更新图片
    const updateImage = async () => {
      const url = `http://192.168.1.30:8080/api/frame?t=${Date.now()}`;
      try {
        const response = await fetch(url);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const blob = await response.blob();
        const imageUrl = URL.createObjectURL(blob);
        if (imgRef.current) {
          if (imgRef.current.dataset.oldUrl) {
            URL.revokeObjectURL(imgRef.current.dataset.oldUrl);
          }
          imgRef.current.src = imageUrl;
          imgRef.current.dataset.oldUrl = imageUrl;
        }
      } catch (err) {
        errorCountRef.current++;
        if (errorCountRef.current >= 3) {
          setError('连接失败');
          setImageLoaded(false);
        }
      }
    };

    const handleLoad = () => {
      errorCountRef.current = 0;
      setError('');
      setImageLoaded(true);
      if (img.naturalWidth && img.naturalHeight) {
        setImgInfo({ width: img.naturalWidth, height: img.naturalHeight });
      }
    };

    img.addEventListener('load', handleLoad);
    img.addEventListener('error', () => { errorCountRef.current++; });

    updateImage();
    const imageInterval = setInterval(updateImage, 500);

    // 获取状态
    const fetchStatus = async () => {
      try {
        const response = await api.getStatus();
        setStatus(response.data);
      } catch (err) {}
    };
    fetchStatus();
    const statusInterval = setInterval(fetchStatus, 1000);

    return () => {
      clearInterval(imageInterval);
      clearInterval(statusInterval);
      img.removeEventListener('load', handleLoad);
    };
  }, []);

  const handleConfigChange = (e) => {
    const { name, value } = e.target;
    setConfig(prev => ({
      ...prev,
      [name]: ['camera_id', 'min_keypoints'].includes(name)
        ? parseInt(value) || 0
        : ['upload_interval', 'detection_conf_threshold', 'keypoint_conf_threshold'].includes(name)
        ? parseFloat(value) || 0
        : value
    }));
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const response = await api.updateConfig(config);
      setMessage(response.data.message || '已保存');
      setTimeout(() => setMessage(''), 2000);
    } catch (err) {
      setMessage('保存失败');
    } finally {
      setSaving(false);
    }
  };

  const handleRestartCamera = async () => {
    try {
      await api.restartCamera();
    } catch (err) {}
  };

  return (
    <div style={{ 
      display: 'flex', 
      height: '100vh', 
      backgroundColor: '#1a1a1a',
      fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
    }}>
      {/* 左侧：视频区域 */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
        {/* 顶部状态栏 */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '8px 12px',
          backgroundColor: '#252525',
          borderBottom: '1px solid #333',
          fontSize: '12px',
          color: '#aaa'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
              <span style={{
                width: '6px',
                height: '6px',
                borderRadius: '50%',
                backgroundColor: status?.camera_running ? '#4caf50' : '#f44336'
              }}></span>
              <span>{status?.camera_name?.split(':')[0] || '摄像头'}</span>
            </div>
            <span style={{ color: '#555' }}>|</span>
            <span>
              FPS <strong style={{ color: status?.fps > 5 ? '#4caf50' : status?.fps > 1 ? '#ff9800' : '#f44336' }}>
                {status?.fps?.toFixed(1) || '0'}
              </strong>
            </span>
            <span>
              检测 <strong style={{ color: '#2196f3' }}>{status?.person_count || 0}</strong>
            </span>
            {imgInfo && <span>{imgInfo.width}×{imgInfo.height}</span>}
            <span style={{
              padding: '1px 6px',
              backgroundColor: status?.device_mode === 'gpu' ? '#1b5e20' : '#0d47a1',
              borderRadius: '3px',
              fontSize: '10px',
              color: '#fff'
            }}>
              {status?.device_mode?.toUpperCase() || 'CPU'}
            </span>
            <span style={{
              padding: '1px 6px',
              backgroundColor: '#6a1b9a',
              borderRadius: '3px',
              fontSize: '10px',
              color: '#fff'
            }}>
              {status?.model_type?.toUpperCase() || 'N'}
            </span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ fontSize: '11px' }}>#{status?.frame_id || 0}</span>
            {!status?.camera_running && (
              <button onClick={handleRestartCamera} style={{
                padding: '3px 8px',
                fontSize: '11px',
                backgroundColor: '#2196f3',
                color: '#fff',
                border: 'none',
                borderRadius: '3px',
                cursor: 'pointer'
              }}>重启</button>
            )}
            <button onClick={() => setShowConfig(!showConfig)} style={{
              padding: '3px 8px',
              fontSize: '11px',
              backgroundColor: showConfig ? '#4caf50' : '#555',
              color: '#fff',
              border: 'none',
              borderRadius: '3px',
              cursor: 'pointer'
            }}>⚙</button>
          </div>
        </div>

        {/* 视频画面 */}
        <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', position: 'relative', overflow: 'hidden' }}>
          {error && (
            <div style={{
              position: 'absolute',
              top: '10px',
              left: '50%',
              transform: 'translateX(-50%)',
              padding: '6px 12px',
              backgroundColor: 'rgba(244, 67, 54, 0.9)',
              color: '#fff',
              borderRadius: '4px',
              fontSize: '12px',
              zIndex: 10
            }}>{error}</div>
          )}
          
          <img
            ref={imgRef}
            alt="实时画面"
            style={{
              maxWidth: '100%',
              maxHeight: '100%',
              display: imageLoaded ? 'block' : 'none'
            }}
          />
          
          {!imageLoaded && (
            <div style={{ color: '#555', textAlign: 'center' }}>
              <div style={{ fontSize: '48px', marginBottom: '10px' }}>📷</div>
              <div>等待画面...</div>
            </div>
          )}

          {imageLoaded && (
            <div style={{
              position: 'absolute',
              top: '10px',
              left: '10px',
              display: 'flex',
              gap: '5px'
            }}>
              <span style={{
                padding: '2px 8px',
                backgroundColor: 'rgba(76, 175, 80, 0.9)',
                color: '#fff',
                borderRadius: '3px',
                fontSize: '10px',
                fontWeight: '600'
              }}>● LIVE</span>
              {status?.person_count > 0 && (
                <span style={{
                  padding: '2px 8px',
                  backgroundColor: 'rgba(33, 150, 243, 0.9)',
                  color: '#fff',
                  borderRadius: '3px',
                  fontSize: '10px',
                  fontWeight: '600'
                }}>👤 {status.person_count}</span>
              )}
            </div>
          )}
        </div>

        {/* 底部上传统计 */}
        {status?.upload_stats && (status.upload_stats.success > 0 || status.upload_stats.failed > 0) && (
          <div style={{
            padding: '6px 12px',
            backgroundColor: '#252525',
            borderTop: '1px solid #333',
            fontSize: '11px',
            color: '#888',
            display: 'flex',
            gap: '15px'
          }}>
            <span>上传: <strong style={{ color: '#4caf50' }}>{status.upload_stats.success}</strong></span>
            {status.upload_stats.failed > 0 && <span>失败: <strong style={{ color: '#f44336' }}>{status.upload_stats.failed}</strong></span>}
          </div>
        )}
      </div>

      {/* 右侧：配置面板 */}
      {showConfig && (
        <div style={{
          width: '280px',
          backgroundColor: '#252525',
          borderLeft: '1px solid #333',
          display: 'flex',
          flexDirection: 'column',
          fontSize: '12px'
        }}>
          <div style={{
            padding: '10px 12px',
            borderBottom: '1px solid #333',
            fontWeight: '600',
            color: '#fff',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center'
          }}>
            <span>⚙ 配置</span>
            {message && <span style={{ fontSize: '11px', color: message.includes('失败') ? '#f44336' : '#4caf50' }}>{message}</span>}
          </div>

          <div style={{ flex: 1, overflow: 'auto', padding: '10px 12px' }}>
            {/* 硬件 */}
            <div style={{ marginBottom: '12px' }}>
              <div style={{ color: '#888', fontSize: '10px', marginBottom: '6px', textTransform: 'uppercase' }}>硬件</div>
              <div style={{ marginBottom: '8px' }}>
                <label style={labelStyle}>摄像头 *</label>
                <select name="camera_id" value={config.camera_id} onChange={handleConfigChange} style={inputStyle}>
                  {cameras.map(cam => (
                    <option key={cam.id} value={cam.id}>video{cam.id}: {cam.name}</option>
                  ))}
                </select>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
                <div>
                  <label style={labelStyle}>设备 *</label>
                  <select name="device_mode" value={config.device_mode} onChange={handleConfigChange} style={inputStyle}>
                    <option value="cpu">CPU</option>
                    <option value="gpu">GPU</option>
                  </select>
                </div>
                <div>
                  <label style={labelStyle}>模型 *</label>
                  <select name="model_type" value={config.model_type || 'n'} onChange={handleConfigChange} style={inputStyle}>
                    <option value="n">Nano (快)</option>
                    <option value="s">Small (均衡)</option>
                    <option value="m">Medium (精准)</option>
                    <option value="l">Large (高精)</option>
                    <option value="x">XLarge (最精)</option>
                  </select>
                </div>
              </div>
            </div>

            {/* 检测参数 */}
            <div style={{ marginBottom: '12px' }}>
              <div style={{ color: '#4caf50', fontSize: '10px', marginBottom: '6px', textTransform: 'uppercase' }}>检测参数 (实时)</div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '6px' }}>
                <div>
                  <label style={labelStyle}>人体</label>
                  <input
                    type="number"
                    name="detection_conf_threshold"
                    value={config.detection_conf_threshold}
                    onChange={handleConfigChange}
                    step="0.05"
                    min="0.1"
                    max="0.95"
                    style={inputStyle}
                  />
                </div>
                <div>
                  <label style={labelStyle}>关键点</label>
                  <input
                    type="number"
                    name="keypoint_conf_threshold"
                    value={config.keypoint_conf_threshold}
                    onChange={handleConfigChange}
                    step="0.05"
                    min="0.1"
                    max="0.9"
                    style={inputStyle}
                  />
                </div>
                <div>
                  <label style={labelStyle}>最少点</label>
                  <input
                    type="number"
                    name="min_keypoints"
                    value={config.min_keypoints}
                    onChange={handleConfigChange}
                    min="1"
                    max="17"
                    style={inputStyle}
                  />
                </div>
              </div>
            </div>

            {/* 上传 */}
            <div style={{ marginBottom: '12px' }}>
              <div style={{ color: '#888', fontSize: '10px', marginBottom: '6px', textTransform: 'uppercase' }}>数据上传 *</div>
              <div style={{ marginBottom: '8px' }}>
                <label style={labelStyle}>API 地址</label>
                <input
                  type="text"
                  name="api_url"
                  value={config.api_url}
                  onChange={handleConfigChange}
                  placeholder="https://..."
                  style={inputStyle}
                />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '6px' }}>
                <div>
                  <label style={labelStyle}>Token</label>
                  <input
                    type="password"
                    name="api_token"
                    value={config.api_token}
                    onChange={handleConfigChange}
                    style={inputStyle}
                  />
                </div>
                <div>
                  <label style={labelStyle}>间隔(秒)</label>
                  <input
                    type="number"
                    name="upload_interval"
                    value={config.upload_interval}
                    onChange={handleConfigChange}
                    step="0.5"
                    min="0.1"
                    style={inputStyle}
                  />
                </div>
              </div>
            </div>

            <div style={{ fontSize: '10px', color: '#666', marginBottom: '10px' }}>
              * 标记项修改后需重启服务
            </div>
          </div>

          <div style={{ padding: '10px 12px', borderTop: '1px solid #333' }}>
            <button
              onClick={handleSave}
              disabled={saving}
              style={{
                width: '100%',
                padding: '8px',
                backgroundColor: saving ? '#555' : '#2196f3',
                color: '#fff',
                border: 'none',
                borderRadius: '4px',
                fontSize: '12px',
                fontWeight: '500',
                cursor: saving ? 'not-allowed' : 'pointer'
              }}
            >
              {saving ? '保存中...' : '💾 保存'}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
