import axios from 'axios';

export const getTables = () =>
  axios.get('/api/tables/');

export const assignTable = (tableId, customerId) =>
  axios.post(`/api/tables/${tableId}/assign/`, { customer_id: customerId });
