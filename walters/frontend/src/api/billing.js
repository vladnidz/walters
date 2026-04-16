import axios from 'axios';

export const getInvoice = (orderId) =>
  axios.get(`/api/billing/invoice/${orderId}/`);

export const payInvoice = (orderId) =>
  axios.post(`/api/billing/invoice/${orderId}/pay/`);
