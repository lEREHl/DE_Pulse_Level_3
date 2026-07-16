with jobs as (

    select
        source_id,
        lower(description) as description
    from {{ ref('stg_jobs') }}
    where description is not null

),

skill_flags as (

    select
        source_id,

        -- flag each skill: 1 if mentioned in description, 0 if not
        case when description like '%python%' then 1 else 0 end as python,
        case when description like '%sql%' then 1 else 0 end as sql,
        case when description like '%spark%' then 1 else 0 end as spark,
        case when description like '%kafka%' then 1 else 0 end as kafka,
        case when description like '%airflow%' then 1 else 0 end as airflow,
        case when description like '%dbt%' then 1 else 0 end as dbt,
        case when description like '%docker%' then 1 else 0 end as docker,
        case when description like '%aws%' then 1 else 0 end as aws,
        case when description like '%azure%' then 1 else 0 end as azure,
        case when description like '%gcp%' then 1 else 0 end as gcp,
        case when description like '%bigquery%' then 1 else 0 end as bigquery,
        case when description like '%snowflake%' then 1 else 0 end as snowflake,
        case when description like '%databricks%' then 1 else 0 end as databricks,
        case when description like '%pandas%' then 1 else 0 end as pandas,
        case when description like '%kubernetes%' then 1 else 0 end as kubernetes,
        case when description like '%redshift%' then 1 else 0 end as redshift,
        case when description like '%hadoop%' then 1 else 0 end as hadoop,
        case when description like '%scala%' then 1 else 0 end as scala,
        case when description like '%java%' then 1 else 0 end as java,
        case when description like '%tableau%' then 1 else 0 end as tableau

    from jobs

),

skill_totals as (

    -- unpivot: turn columns into rows
    select 'python'      as skill, sum(python)      as job_count from skill_flags union all
    select 'sql'         as skill, sum(sql)          as job_count from skill_flags union all
    select 'spark'       as skill, sum(spark)        as job_count from skill_flags union all
    select 'kafka'       as skill, sum(kafka)        as job_count from skill_flags union all
    select 'airflow'     as skill, sum(airflow)      as job_count from skill_flags union all
    select 'dbt'         as skill, sum(dbt)          as job_count from skill_flags union all
    select 'docker'      as skill, sum(docker)       as job_count from skill_flags union all
    select 'aws'         as skill, sum(aws)          as job_count from skill_flags union all
    select 'azure'       as skill, sum(azure)        as job_count from skill_flags union all
    select 'gcp'         as skill, sum(gcp)          as job_count from skill_flags union all
    select 'bigquery'    as skill, sum(bigquery)     as job_count from skill_flags union all
    select 'snowflake'   as skill, sum(snowflake)    as job_count from skill_flags union all
    select 'databricks'  as skill, sum(databricks)   as job_count from skill_flags union all
    select 'pandas'      as skill, sum(pandas)       as job_count from skill_flags union all
    select 'kubernetes'  as skill, sum(kubernetes)   as job_count from skill_flags union all
    select 'redshift'    as skill, sum(redshift)     as job_count from skill_flags union all
    select 'hadoop'      as skill, sum(hadoop)       as job_count from skill_flags union all
    select 'scala'       as skill, sum(scala)        as job_count from skill_flags union all
    select 'java'        as skill, sum(java)         as job_count from skill_flags union all
    select 'tableau'     as skill, sum(tableau)      as job_count from skill_flags

)

select
    skill,
    job_count,
    round(job_count * 100.0 / (select count(*) from {{ ref('stg_jobs') }}), 1) as pct_of_jobs
from skill_totals
where job_count > 0
order by job_count desc