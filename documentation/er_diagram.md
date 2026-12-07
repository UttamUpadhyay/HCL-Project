# Entity relationship diagram

    erDiagram
        CATEGORIES ||--o{ EXPENSES : classifies
        CATEGORIES ||--o{ MONTHLY_BUDGETS : receives

        CATEGORIES {
            NUMBER category_id PK
            VARCHAR2 category_name UK
        }
        EXPENSES {
            NUMBER transaction_id PK
            DATE transaction_date
            VARCHAR2 description
            NUMBER amount
            NUMBER category_id FK
            VARCHAR2 payment_method
            VARCHAR2 transaction_type
            VARCHAR2 notes
        }
        MONTHLY_BUDGETS {
            NUMBER budget_id PK
            DATE month_start
            NUMBER category_id FK
            NUMBER budget_amount
        }

There is one category row for many expense rows and many monthly budget rows. The unique MONTH_START plus CATEGORY_ID constraint allows only one budget for each category in a month.
