import axios from 'axios';

export const getTables = () =>
  axios.get('/api/tables/');

export const getMyTable = () =>
  axios.get('/api/tables/my/');

export const assignTable = (tableId, customerId, username) =>
  axios.post(`/api/tables/${tableId}/assign/`, username ? { username } : { customer_id: customerId });
