import React, { useState, useEffect } from 'react';
import { api } from '../api';

const inputStyle = {
  width: '100%',
  padding: '6px 10px',
  border: '1px solid #ced4da',
  borderRadius: '4px',
  fontSize: '14px',
  color: '#212529',
  backgroundColor: '#fff',
  boxSizing: 'border-box'
};

const labelStyle = {
  display: 'block',
  marginBottom: '4px',
  color: '#495057',
  fontSize: '13px',
  fontWeight: '500'
};

const hintStyle = {
  fontSize: '11px',
  color: '#6c757d',
  marginTop: '2px'
};

const sectionStyle = {
  marginBottom: '20px',
  padding: '12px',
  backgroundColor: '#f8f9fa',
  borderRadius: '6px',
  border: '1px solid #e9ecef'
};

const sectionTitleStyle = {
  fontSize: '14px',
  fontWeight: '600',
  color: '#343a40',
  marginBottom: '12px',
  paddingBottom: '8px',
  borderBottom: '1px solid #dee2e6'
};

function ConfigPage() {
  const [config, setConfig] = useState({
    camera_id: 0,
    device_mode: 'cpu',
    api_url: '',
    api_token: '',
    upload_interval: 1.0,
    model_path: '',
    web_port: 8080,
    detection_conf_threshold: 0.5,
    keypoint_conf_threshold: 0.3,
    min_keypoints: 5
  });
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [availableCameras, setAvailableCameras] = useState([]);
  const [detectingCameras, setDetectingCameras] = useState(false);

  useEffect(() => {
    loadConfig();
    detectCameras();
  }, []);

  const loadConfig = async () => {
    try {
      const response = await api.getConfig();
      setConfig(response.data);
      setMessage('');
    } catch (error) {
      const errorMsg = error.response?.data?.message || error.message || '未知错误';
      setMessage('加载配置失败: ' + errorMsg);
    }
  };

  const detectCameras = async () => {
    setDetectingCameras(true);
    try {
      const response = await api.getCameras();
      setAvailableCameras(response.data.cameras || []);
    } catch (error) {
      console.error('检测摄像头失败:', error);
    } finally {
      setDetectingCameras(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMessage('');

    try {
      const response = await api.updateConfig(config);
      setMessage(response.data.message || '配置已保存');
      setTimeout(() => setMessage(''), 3000);
    } catch (error) {
      const errorMsg = error.response?.data?.message || error.message || '未知错误';
      setMessage('保存失败: ' + errorMsg);
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setConfig(prev => ({
      ...prev,
      [name]: name === 'camera_id' || name === 'web_port' || name === 'min_keypoints'
        ? parseInt(value) || 0
        : name === 'upload_interval' || name === 'detection_conf_threshold' || name === 'keypoint_conf_threshold'
        ? parseFloat(value) || 0
        : value
    }));
  };

  return (
    <div style={{ padding: '16px', maxWidth: '520px', margin: '0 auto', color: '#212529', backgroundColor: '#fff' }}>
      <h1 style={{ fontSize: '20px', fontWeight: '600', marginBottom: '16px', color: '#212529' }}>系统配置</h1>
      
      {message && (
        <div style={{
          padding: '8px 12px',
          marginBottom: '16px',
          backgroundColor: message.includes('失败') ? '#fff3cd' : '#d4edda',
          border: `1px solid ${message.includes('失败') ? '#ffc107' : '#28a745'}`,
          borderRadius: '4px',
          color: message.includes('失败') ? '#856404' : '#155724',
          fontSize: '13px'
        }}>
          {message}
        </div>
      )}

      <form onSubmit={handleSubmit}>
        {/* 硬件设置 */}
        <div style={sectionStyle}>
          <div style={sectionTitleStyle}>📷 硬件设置</div>
          
          <div style={{ marginBottom: '10px' }}>
            <label style={labelStyle}>摄像头</label>
            <div style={{ display: 'flex', gap: '8px' }}>
              <select
                name="camera_id"
                value={availableCameras.length > 0 ? config.camera_id : ''}
                onChange={handleChange}
                style={{ ...inputStyle, flex: 1 }}
                disabled={availableCameras.length === 0}
              >
                {availableCameras.length > 0 ? (
                  availableCameras.map(cam => (
                    <option key={cam.id} value={cam.id}>
                      video{cam.id}: {cam.name}
                    </option>
                  ))
                ) : (
                  <option value="">未检测到摄像头</option>
                )}
              </select>
              <button
                type="button"
                onClick={detectCameras}
                disabled={detectingCameras}
                style={{
                  padding: '6px 12px',
                  backgroundColor: '#6c757d',
                  color: 'white',
                  border: 'none',
                  borderRadius: '4px',
                  fontSize: '13px',
                  cursor: detectingCameras ? 'not-allowed' : 'pointer',
                  whiteSpace: 'nowrap'
                }}
              >
                {detectingCameras ? '...' : '刷新'}
              </button>
            </div>
            <div style={hintStyle}>
              {availableCameras.length > 0 ? `检测到 ${availableCameras.length} 个摄像头` : '请连接摄像头'}
              <span style={{ color: '#dc3545', marginLeft: '8px' }}>* 修改需重启服务</span>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '12px' }}>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>运算设备</label>
              <select name="device_mode" value={config.device_mode || 'cpu'} onChange={handleChange} style={inputStyle}>
                <option value="cpu">CPU</option>
                <option value="gpu">GPU (CUDA)</option>
              </select>
              <div style={hintStyle}>* 修改需重启服务</div>
            </div>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>模型路径</label>
              <input
                type="text"
                name="model_path"
                value={config.model_path || ''}
                onChange={handleChange}
                placeholder="默认模型"
                style={inputStyle}
              />
              <div style={hintStyle}>留空使用默认</div>
            </div>
          </div>
        </div>

        {/* 检测参数 */}
        <div style={sectionStyle}>
          <div style={sectionTitleStyle}>🎯 检测参数 <span style={{ fontWeight: '400', fontSize: '11px', color: '#28a745' }}>（实时生效）</span></div>
          
          <div style={{ display: 'flex', gap: '12px', marginBottom: '10px' }}>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>人体置信度</label>
              <input
                type="number"
                name="detection_conf_threshold"
                value={config.detection_conf_threshold || 0.5}
                onChange={handleChange}
                step="0.05"
                min="0.1"
                max="0.95"
                style={inputStyle}
              />
              <div style={hintStyle}>越高误检越少 (0.5)</div>
            </div>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>关键点置信度</label>
              <input
                type="number"
                name="keypoint_conf_threshold"
                value={config.keypoint_conf_threshold || 0.3}
                onChange={handleChange}
                step="0.05"
                min="0.1"
                max="0.9"
                style={inputStyle}
              />
              <div style={hintStyle}>越高点越准 (0.3)</div>
            </div>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>最少关键点</label>
              <input
                type="number"
                name="min_keypoints"
                value={config.min_keypoints || 5}
                onChange={handleChange}
                min="1"
                max="17"
                style={inputStyle}
              />
              <div style={hintStyle}>1-17 (默认5)</div>
            </div>
          </div>
        </div>

        {/* 上传设置 */}
        <div style={sectionStyle}>
          <div style={sectionTitleStyle}>☁️ 数据上传 <span style={{ fontWeight: '400', fontSize: '11px', color: '#dc3545' }}>（修改需重启）</span></div>
          
          <div style={{ marginBottom: '10px' }}>
            <label style={labelStyle}>API 地址</label>
            <input
              type="text"
              name="api_url"
              value={config.api_url}
              onChange={handleChange}
              placeholder="https://api.example.com/upload"
              style={inputStyle}
            />
          </div>

          <div style={{ display: 'flex', gap: '12px' }}>
            <div style={{ flex: 2 }}>
              <label style={labelStyle}>Bearer Token</label>
              <input
                type="password"
                name="api_token"
                value={config.api_token}
                onChange={handleChange}
                placeholder="认证令牌"
                style={inputStyle}
              />
            </div>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>上传间隔(秒)</label>
              <input
                type="number"
                name="upload_interval"
                value={config.upload_interval}
                onChange={handleChange}
                step="0.5"
                min="0.1"
                style={inputStyle}
              />
            </div>
          </div>
        </div>

        {/* 服务端口 */}
        <div style={sectionStyle}>
          <div style={sectionTitleStyle}>🔧 服务端口 <span style={{ fontWeight: '400', fontSize: '11px', color: '#dc3545' }}>（修改需重启）</span></div>
          <div style={{ display: 'flex', gap: '12px' }}>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>Web 端口</label>
              <input
                type="number"
                name="web_port"
                value={config.web_port}
                onChange={handleChange}
                style={inputStyle}
              />
            </div>
            <div style={{ flex: 2 }}></div>
          </div>
        </div>

        <button
          type="submit"
          disabled={loading}
          style={{
            width: '100%',
            padding: '10px',
            backgroundColor: loading ? '#6c757d' : '#007bff',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            fontSize: '14px',
            fontWeight: '500',
            cursor: loading ? 'not-allowed' : 'pointer'
          }}
        >
          {loading ? '保存中...' : '💾 保存配置'}
        </button>
      </form>
    </div>
  );
}

export default ConfigPage;
