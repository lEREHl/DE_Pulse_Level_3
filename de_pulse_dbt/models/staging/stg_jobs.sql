with source as (

    select * from {{ source('de_pulse', 'raw_jobs') }}

),

cleaned as (

    select
        source_id,

        -- clean title: trim whitespace
        trim(title) as title,

        -- clean company: trim + handle nulls
        case
            when trim(company) = '' then null
            else trim(company)
        end as company,

        -- clean location: trim + handle nulls
        case
            when trim(location) = '' then null
            else trim(location)
        end as location,

        -- salary: keep as-is, already numeric
        salary_min,
        salary_max,

        -- derived: salary midpoint for analysis
        case
            when salary_min is not null and salary_max is not null
            then round((salary_min + salary_max) / 2, 0)
            else null
        end as salary_mid,

        -- contract info
        contract_type,
        contract_time,

        -- description: trim only (keeping full text for skill extraction later)
        trim(description) as description,

        -- timestamps
        scraped_at,
        inserted_at,

        -- source
        source

    from source
    where source_id is not null  -- drop any rows missing the dedup key

)

select * from cleaned