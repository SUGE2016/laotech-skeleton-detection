import axios from 'axios';

// 直接使用后端IP地址
const API_BASE = 'http://192.168.1.30:8080';

export const api = {
  getConfig: () => axios.get(`${API_BASE}/api/config`),
  updateConfig: (config) => axios.post(`${API_BASE}/api/config`, config),
  getStatus: () => axios.get(`${API_BASE}/api/status`),
  getCameras: () => axios.get(`${API_BASE}/api/cameras`),
  restartCamera: () => axios.post(`${API_BASE}/api/camera/restart`),
};

