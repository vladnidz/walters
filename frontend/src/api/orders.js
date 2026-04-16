import axios from 'axios';

export const placeOrder = (data) =>
  axios.post('/api/orders/', data);

export const getOrder = (id) =>
  axios.get(`/api/orders/${id}/`);

export const updateStatus = (id, status) =>
  axios.patch(`/api/orders/${id}/status/`, { status });

export const getKitchenOrders = () =>
  axios.get('/api/orders/kitchen/');

export const getWaiterOrders = () =>
  axios.get('/api/orders/waiter/');
