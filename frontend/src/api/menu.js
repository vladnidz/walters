import axios from 'axios';

export const getMenu = (params = {}) =>
  axios.get('/api/menu/', { params });

export const getMenuItem = (id) =>
  axios.get(`/api/menu/${id}/`);

export const getRecommendations = () =>
  axios.get('/api/menu/recommendations/');

export const createMenuItem = (data) =>
  axios.post('/api/menu/', data);

export const updateMenuItem = (id, data) =>
  axios.patch(`/api/menu/${id}/`, data);

export const deleteMenuItem = (id) =>
  axios.delete(`/api/menu/${id}/`);
