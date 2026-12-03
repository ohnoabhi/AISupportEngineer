SELECT payment_id, status, event_at
FROM support.payments
WHERE order_id = 'ORD-00001'
ORDER BY event_at ASC;
