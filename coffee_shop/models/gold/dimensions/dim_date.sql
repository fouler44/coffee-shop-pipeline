with days as (

    {{ 
        dbt.date_spine(
            'day',
            "date_from_parts(2025, 1, 1)",
            "date_from_parts(2026, 1, 1)"
        ) 
    }}
),

final as (
    select
        date_day :: date as date_day,
        year(date_day) as calendar_year,
        quarter(date_day) as calendar_quarter,
        month(date_day) as month_number,
        cast(date_trunc('month', date_day) as date) as month_start_date,
        dayofweekiso(date_day) as iso_day_of_week,
        dayofweekiso(date_day) in (6, 7) as is_weekend

    from days
)

select *
from final