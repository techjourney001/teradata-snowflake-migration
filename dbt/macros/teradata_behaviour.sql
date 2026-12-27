{# The places where the same SQL gives a different answer in Teradata and Snowflake. See docs/differences.md #}

{# Teradata compares NOT CASESPECIFIC columns without case or trailing spaces #}
{% macro case_blind(column) %}lower(rtrim({{ column }})){% endmacro %}

{# A Teradata CAST to DECIMAL rounds an exact half to the even digit; Snowflake rounds it away from zero #}
{% macro cast_half_even(expression, scale) %}{{ return(adapter.dispatch('cast_half_even')(expression, scale)) }}{% endmacro %}
{% macro default__cast_half_even(expression, scale) %}cast(round({{ expression }}, {{ scale }}, 'HALF_TO_EVEN') as decimal(12, {{ scale }})){% endmacro %}
{% macro duckdb__cast_half_even(expression, scale) %}cast(round_even({{ expression }}, {{ scale }}) as decimal(12, {{ scale }})){% endmacro %}

{# Teradata truncates BIGINT / BIGINT; Snowflake returns decimals. Dividing without the remainder is exact. #}
{% macro whole_division(numerator, denominator) %}cast(({{ numerator }} - mod({{ numerator }}, nullif({{ denominator }}, 0))) / nullif({{ denominator }}, 0) as bigint){% endmacro %}
