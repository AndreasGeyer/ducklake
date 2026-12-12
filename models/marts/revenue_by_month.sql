select
    date_trunc('month', order_date) as month,
    category,
    count(*) as orders,
    sum(revenue) as revenue
from {{ ref('fct_orders') }}
group by all
order by month, category
