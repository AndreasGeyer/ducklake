select
    o.order_id,
    o.order_date,
    c.customer_id,
    c.name as customer_name,
    c.country,
    p.product_name,
    p.category,
    o.quantity,
    o.quantity * p.unit_price as revenue
from {{ ref('stg_orders') }} o
join {{ ref('stg_customers') }} c using (customer_id)
join {{ ref('stg_products') }} p using (product_id)
