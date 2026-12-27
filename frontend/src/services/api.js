import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 90000,
})

export const systemApi = {
  health: () => api.get('/health').then((r) => r.data),
  capabilities: () => api.get('/capabilities').then((r) => r.data),
  sampleImages: () => api.get('/sample-images').then((r) => r.data),
}

export const projectsApi = {
  list: () => api.get('/projects').then((r) => r.data),
  create: (data) => api.post('/projects', data).then((r) => r.data),
  get: (id) => api.get(`/projects/${id}`).then((r) => r.data),
  update: (id, data) => api.put(`/projects/${id}`, data).then((r) => r.data),
  remove: (id) => api.delete(`/projects/${id}`).then((r) => r.data),
  uploadImage: (formData) =>
    api
      .post('/projects/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data),
  useSampleImage: (id, filename = 'modern_house_sample.jpg') =>
    api
      .post(`/projects/${id}/use-sample-image`, null, { params: { filename } })
      .then((r) => r.data),
}

export const regionsApi = {
  list: (projectId) => api.get(`/projects/${projectId}/regions`).then((r) => r.data),
  create: (projectId, data) =>
    api.post(`/projects/${projectId}/regions`, data).then((r) => r.data),
  update: (projectId, regionId, data) =>
    api.put(`/projects/${projectId}/regions/${regionId}`, data).then((r) => r.data),
  remove: (projectId, regionId) =>
    api.delete(`/projects/${projectId}/regions/${regionId}`).then((r) => r.data),
  assistSegment: (projectId, data) =>
    api.post(`/projects/${projectId}/regions/assist-segment`, data).then((r) => r.data),
}

export const materialsApi = {
  list: (category) =>
    api.get('/materials', { params: category ? { category } : {} }).then((r) => r.data),
  create: (data) => api.post('/materials', data).then((r) => r.data),
  createWithMedia: (formData) =>
    api
      .post('/materials/media', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data),
  update: (id, data) => api.put(`/materials/${id}`, data).then((r) => r.data),
  updateWithMedia: (id, formData) =>
    api
      .put(`/materials/${id}/media`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data),
  remove: (id) => api.delete(`/materials/${id}`).then((r) => r.data),
}

export const assignmentsApi = {
  list: (projectId, designVersion) =>
    api
      .get(`/projects/${projectId}/assignments`, {
        params: designVersion ? { design_version: designVersion } : {},
      })
      .then((r) => r.data),
  upsert: (projectId, data) =>
    api.post(`/projects/${projectId}/assignments`, data).then((r) => r.data),
  remove: (projectId, assignmentId) =>
    api.delete(`/projects/${projectId}/assignments/${assignmentId}`).then((r) => r.data),
  applyPreset: (projectId, data) =>
    api.post(`/projects/${projectId}/assignments/preset`, data).then((r) => r.data),
}

export const redesignApi = {
  generate: (projectId, data) =>
    api.post(`/projects/${projectId}/redesign`, data).then((r) => r.data),
  list: (projectId) => api.get(`/projects/${projectId}/redesigns`).then((r) => r.data),
}

export const measurementsApi = {
  list: (projectId) => api.get(`/projects/${projectId}/measurements`).then((r) => r.data),
  saveBatch: (projectId, data) =>
    api.post(`/projects/${projectId}/measurements`, data).then((r) => r.data),
}

export const estimationApi = {
  run: (projectId, data) =>
    api.post(`/projects/${projectId}/estimation`, data).then((r) => r.data),
  latest: (projectId, designVersion) =>
    api
      .get(`/projects/${projectId}/estimation`, {
        params: designVersion ? { design_version: designVersion } : {},
      })
      .then((r) => r.data),
  standaloneCalculate: (data) =>
    api.post('/estimation/calculate', data).then((r) => r.data),
}

export const reportsApi = {
  downloadUrl: (projectId, designVersion) =>
    `/api/projects/${projectId}/report${designVersion ? `?design_version=${designVersion}` : ''}`,
}

export default api
