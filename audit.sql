-- Aggregate positive shipments with a unique identifier for quantity reconciliation.
-- Every occurrence of a duplicated identifier is held for review.
WITH duplicate_ids AS (
    SELECT shipment_id, COUNT(*) AS row_count
    FROM shipments
    GROUP BY shipment_id
    HAVING COUNT(*) > 1
),
quantity_by_order AS (
    SELECT s.order_id, SUM(s.shipped_qty) AS shipped_qty
    FROM shipments AS s
    LEFT JOIN duplicate_ids AS d ON d.shipment_id = s.shipment_id
    WHERE d.shipment_id IS NULL AND s.shipped_qty > 0
    GROUP BY s.order_id
),
reconciliation AS (
    SELECT o.order_id, o.status, o.ordered_qty, COALESCE(q.shipped_qty, 0) AS shipped_qty
    FROM orders AS o
    LEFT JOIN quantity_by_order AS q ON q.order_id = o.order_id
),
findings AS (
    SELECT 'DUPLICATE_SHIPMENT' AS rule, 'SHIPMENT' AS entity_type,
           shipment_id AS entity_id, 'Rows: ' || row_count AS detail
    FROM duplicate_ids
    UNION ALL
    SELECT 'ORPHAN_SHIPMENT', 'SHIPMENT', s.shipment_id,
           'Unknown order: ' || s.order_id
    FROM shipments AS s
    LEFT JOIN orders AS o ON o.order_id = s.order_id
    WHERE o.order_id IS NULL
    UNION ALL
    SELECT 'INVALID_SHIPMENT_QTY', 'SHIPMENT', shipment_id,
           'Quantity: ' || shipped_qty
    FROM shipments
    WHERE shipped_qty <= 0
    UNION ALL
    SELECT 'CANCELLED_ORDER_SHIPPED', 'ORDER', o.order_id, 'Positive shipment recorded'
    FROM orders AS o
    WHERE o.status = 'CANCELLED'
      AND EXISTS (
          SELECT 1 FROM shipments AS s
          WHERE s.order_id = o.order_id AND s.shipped_qty > 0
      )
    UNION ALL
    SELECT 'OVER_SHIPPED', 'ORDER', order_id,
           'Ordered: ' || ordered_qty || ', shipped: ' || shipped_qty
    FROM reconciliation
    WHERE shipped_qty > ordered_qty
    UNION ALL
    SELECT 'CLOSED_ORDER_SHORT', 'ORDER', order_id,
           'Ordered: ' || ordered_qty || ', shipped: ' || shipped_qty
    FROM reconciliation
    WHERE status = 'SHIPPED' AND shipped_qty < ordered_qty
)
SELECT DISTINCT rule, entity_type, entity_id, detail
FROM findings
ORDER BY rule, entity_type, entity_id, detail;
