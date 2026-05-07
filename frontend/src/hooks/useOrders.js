import { useState, useCallback } from 'react';
import { getOrder } from '../api/orders';
import { useWebSocket } from './useWebSocket';

export function useOrderTracking(orderId) {
  const [order, setOrder] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchOrder = useCallback(async () => {
    if (!orderId) return;
    try {
      setLoading(true);
      const res = await getOrder(orderId);
      setOrder(res.data);
    } catch (err) {
      setError('Failed to load order');
    } finally {
      setLoading(false);
    }
  }, [orderId]);

  const handleWsMessage = useCallback((data) => {
    if (data.type === 'order_status_update' && data.order_id === orderId) {
      setOrder((prev) => prev ? { ...prev, status: data.status, updated_at: data.updated_at } : prev);
    }
  }, [orderId]);

  useWebSocket(orderId ? `/ws/orders/${orderId}/` : null, handleWsMessage);

  return { order, loading, error, fetchOrder };
}
