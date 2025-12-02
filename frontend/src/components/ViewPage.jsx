import React, { useEffect, useRef, useState } from 'react';
import { api } from '../api';

function ViewPage() {
  const imgRef = useRef(null);
  const [error, setError] = useState('');
  const [imgInfo, setImgInfo] = useState(null);
  const [status, setStatus] = useState(null);
  const [imageLoaded, setImageLoaded] = useState(false);
  const errorCountRef = useRef(0);

  useEffect(() => {
    const img = imgRef.current;
    if (!img) return;

    const updateImage = async () => {
      const timestamp = new Date().getTime();
      const url = `http://192.168.1.30:8080/api/frame?t=${timestamp}`;
      
      try {
        const response = await fetch(url);
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }
        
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
          setError(`连接失败: ${err.message}`);
          setImageLoaded(false);
        }
      }
    };

    updateImage();
    const imageInterval = setInterval(updateImage, 500); // 提高刷新率

    const handleLoad = () => {
      errorCountRef.current = 0;
      if (img.naturalWidth && img.naturalHeight) {
        setImgInfo({ width: img.naturalWidth, height: img.naturalHeight });
        setError('');
        setImageLoaded(true);
      }
    };

    const handleError = () => {
      errorCountRef.current++;
      if (errorCountRef.current >= 3) {
        setImageLoaded(false);
      }
    };

    img.addEventListener('load', handleLoad);
    img.addEventListener('error', handleError);

    // 获取状态
    const fetchStatus = async () => {
      try {
        const response = await api.getStatus();
        setStatus(response.data);
      } catch (err) {
        console.error('获取状态失败');
      }
    };
    fetchStatus();
    const statusInterval = setInterval(fetchStatus, 1000);

    return () => {
      clearInterval(imageInterval);
      clearInterval(statusInterval);
      img.removeEventListener('load', handleLoad);
      img.removeEventListener('error', handleError);
    };
  }, []);

  const handleRestartCamera = async () => {
    try {
      await api.restartCamera();
      setError('');
    } catch (err) {
      setError('重启失败');
    }
  };

  return (
    <div style={{ padding: '12px 16px', backgroundColor: '#f5f5f5', minHeight: '100vh' }}>
      {/* 顶部状态栏 */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '8px 12px',
        backgroundColor: '#fff',
        borderRadius: '6px',
        marginBottom: '12px',
        boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
        fontSize: '13px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
          {/* 摄像头状态 */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{
              width: '8px',
              height: '8px',
              borderRadius: '50%',
              backgroundColor: status?.camera_running ? '#28a745' : '#dc3545'
            }}></span>
            <span style={{ color: '#495057' }}>
              {status?.camera_name ? status.camera_name.split(':')[0] : '摄像头'}
            </span>
          </div>

          {/* 分隔符 */}
          <span style={{ color: '#dee2e6' }}>|</span>

          {/* FPS */}
          <div>
            <span style={{ color: '#6c757d' }}>FPS </span>
            <span style={{ fontWeight: '600', color: status?.fps > 5 ? '#28a745' : status?.fps > 1 ? '#ffc107' : '#dc3545' }}>
              {status?.fps?.toFixed(1) || '0.0'}
            </span>
          </div>

          {/* 检测人数 */}
          <div>
            <span style={{ color: '#6c757d' }}>检测 </span>
            <span style={{ fontWeight: '600', color: '#007bff' }}>
              {status?.person_count || 0}
            </span>
            <span style={{ color: '#6c757d' }}> 人</span>
          </div>

          {/* 分辨率 */}
          {imgInfo && (
            <div style={{ color: '#6c757d' }}>
              {imgInfo.width}×{imgInfo.height}
            </div>
          )}

          {/* 设备 */}
          <div style={{
            padding: '2px 8px',
            backgroundColor: status?.device_mode === 'gpu' ? '#e8f5e9' : '#e3f2fd',
            borderRadius: '4px',
            fontSize: '11px',
            fontWeight: '500',
            color: status?.device_mode === 'gpu' ? '#2e7d32' : '#1565c0'
          }}>
            {status?.device_mode?.toUpperCase() || 'CPU'}
          </div>
        </div>

        {/* 右侧：帧数和重启按钮 */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span style={{ color: '#6c757d', fontSize: '12px' }}>
            帧 #{status?.frame_id || 0}
          </span>
          {!status?.camera_running && (
            <button
              onClick={handleRestartCamera}
              style={{
                padding: '4px 10px',
                fontSize: '12px',
                backgroundColor: '#007bff',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: 'pointer'
              }}
            >
              重启
            </button>
          )}
        </div>
      </div>

      {/* 错误提示 */}
      {error && (
        <div style={{
          padding: '8px 12px',
          marginBottom: '12px',
          backgroundColor: '#fff3cd',
          border: '1px solid #ffc107',
          borderRadius: '4px',
          color: '#856404',
          fontSize: '13px'
        }}>
          {error}
        </div>
      )}

      {/* 视频画面 */}
      <div style={{
        backgroundColor: '#000',
        borderRadius: '6px',
        overflow: 'hidden',
        position: 'relative',
        maxWidth: '960px'
      }}>
        <img
          ref={imgRef}
          alt="实时画面"
          style={{
            width: '100%',
            display: imageLoaded ? 'block' : 'none'
          }}
        />
        
        {!imageLoaded && (
          <div style={{
            width: '100%',
            aspectRatio: '4/3',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            backgroundColor: '#1a1a1a',
            color: '#666'
          }}>
            <div style={{ fontSize: '40px', marginBottom: '12px' }}>📷</div>
            <div style={{ fontSize: '14px' }}>等待画面...</div>
          </div>
        )}

        {/* 画面上的状态指示 */}
        {imageLoaded && (
          <div style={{
            position: 'absolute',
            top: '8px',
            left: '8px',
            display: 'flex',
            gap: '6px'
          }}>
            <span style={{
              padding: '3px 8px',
              backgroundColor: 'rgba(40, 167, 69, 0.85)',
              color: '#fff',
              borderRadius: '4px',
              fontSize: '11px',
              fontWeight: '500'
            }}>
              ● LIVE
            </span>
            {status?.person_count > 0 && (
              <span style={{
                padding: '3px 8px',
                backgroundColor: 'rgba(0, 123, 255, 0.85)',
                color: '#fff',
                borderRadius: '4px',
                fontSize: '11px',
                fontWeight: '500'
              }}>
                👤 {status.person_count}
              </span>
            )}
          </div>
        )}
      </div>

      {/* 上传统计（折叠显示） */}
      {status?.upload_stats && (status.upload_stats.success > 0 || status.upload_stats.failed > 0) && (
        <div style={{
          marginTop: '12px',
          padding: '8px 12px',
          backgroundColor: '#fff',
          borderRadius: '6px',
          fontSize: '12px',
          color: '#6c757d',
          display: 'flex',
          gap: '16px'
        }}>
          <span>上传: <strong style={{ color: '#28a745' }}>{status.upload_stats.success}</strong> 成功</span>
          {status.upload_stats.failed > 0 && (
            <span><strong style={{ color: '#dc3545' }}>{status.upload_stats.failed}</strong> 失败</span>
          )}
          {status.upload_stats.last_upload_time && (
            <span>最近: {new Date(status.upload_stats.last_upload_time * 1000).toLocaleTimeString()}</span>
          )}
        </div>
      )}
    </div>
  );
}

export default ViewPage;
