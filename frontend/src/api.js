import axios from 'axios';

// 使用相对路径，自动适配当前访问的域名和端口
const API_BASE = '';

export const api = {
  getConfig: () => axios.get(`${API_BASE}/api/config`),
  updateConfig: (config) => axios.post(`${API_BASE}/api/config`, config),
  getStatus: () => axios.get(`${API_BASE}/api/status`),
  getCameras: () => axios.get(`${API_BASE}/api/cameras`),
  restartCamera: () => axios.post(`${API_BASE}/api/camera/restart`),
};

